# Deployment Runbook

Operating procedure for promoting this PBIP from a developer machine to
production, and for recovering when it goes wrong.

---

## 1. Preconditions

| Requirement | Check |
|---|---|
| Power BI Desktop ≥ 2.120 with PBIP enabled | `Help → About` |
| Fabric capacity or Premium Per User for deployment pipelines | Tenant settings |
| Workspace roles: Admin (Dev), Contributor (Test/Prod) | `Manage access` |
| Warehouse reachable from the gateway | `Test connection` |
| `fabric-cicd` installed | `pip show fabric-cicd` |
| Release gate passes | `./.venv/Scripts/python.exe tools/validate_project.py` |

## 2. Build verification (never skip)

```bash
python scripts/generate_data.py            # deterministic extract, seed 20261206
python tools/build_semantic_model.py       # 16 TMDL tables + relationships + roles
python tools/build_report.py               # 11 pages, 170 visuals
./.venv/Scripts/python.exe tools/validate_project.py
```

Expected output:

```
PASS  186 PBIP JSON files parse cleanly
PASS  185 PBIR files validate against the enhanced-format schemas
PASS  project entry files use the correct Fabric schema families and resolve to the model
PASS  24 TMDL files use /// descriptions and no unsupported properties
PASS  220 report field references resolve to the semantic model
PASS  99 measures pass delimiter and reference checks
PASS  every extract matches its partition: all columns present, no fixed field count, blanks nulled
PASS  32 relationships: single-direction, star-shaped, no ambiguity
PASS  32 foreign keys verified: zero orphan rows
PASS  revenue reconciles: $549,756,717 across FY2023-FY2027 YTD (0.0000% drift)

GATE PASSED: 10 checks, 0 warning(s)
```

If any line is not PASS, stop. A schema failure means the report will not open; a
project-entry failure means Desktop will refuse the `.pbip` before it reads the model; a
TMDL failure means the model parser rejects one keyword; a
reference failure means a visual is broken; a reconciliation failure means a
number is wrong.

## 3. Promotion: Dev → Test

1. Merge to `main` after review. The gate runs on the PR.
2. Deployment pipeline → *Sales Analytics* → Dev → **Deploy to Test**.
3. In Test, verify:
   - all 11 pages load, no error visuals;
   - the 5 synced slicers filter together;
   - drillthrough from page 3 to `9. Account Deep Dive` returns rows;
   - tooltips render on hover (pages 1, 4).
4. RLS impersonation test (`Modeling → View as role`):

| Role | Expected | Failure symptom |
|---|---|---|
| `Executive` | All 4 regions, $101.8M FY2027 YTD | Fewer than 4 regions |
| `RegionalVP` (EMEA user) | EMEA only, 18 territories filtered by region | All regions, or blank |
| `Salesperson` | Only that rep's customers | Other reps visible |

5. Sign-off recorded in the release ticket: name, date, gate output, RLS result.

## 4. Promotion: Test → Prod

1. Business sign-off required (analytics lead + one executive sponsor).
2. Schedule outside 05:45-06:15 UTC (the refresh window).
3. Deployment pipeline → Test → **Deploy to Prod**.
4. Post-deploy checks:
   - refresh completes and `RefreshControl.IsReadyForModel = 1`;
   - Executive Overview total equals the warehouse total for the same filter;
   - Data Quality Score ≥ 98;
   - workspace app updated and the exec distribution list notified.

## 5. Refresh operations

| Time (UTC) | Step | Owner |
|---|---|---|
| 02:00 | Extracts land in `data/inbound/` | Source systems |
| 05:45 | `EXEC audit.usp_RunRefresh` | Scheduler |
| 05:50 | DQ gate evaluated | Procedure |
| 06:00 | Dataset refresh triggered if gate passed | Scheduler |
| 06:15 | Refresh notification to Teams | Scheduler |

**If the gate fails:** the dataset is not refreshed. The previous day's numbers
remain visible and correct-as-of-yesterday. Notify the data owner with the failing
test name from `dq.vw_DataQualityGate` and the `audit.BatchRun` message.

## 6. Rollback

| Scenario | Action | Time to recover |
|---|---|---|
| Bad model deployed | Deployment pipeline → Prod → *Deploy previous version* | 5 min |
| Bad data loaded | `EXEC audit.usp_RunRefresh @FiscalYearToReload = 2026` after fixing the extract | 15 min |
| Gate failing on a false positive | `EXEC audit.usp_RunRefresh @SkipQualityGate = 1` with written approval and a follow-up ticket | 10 min |
| Theme broken / report will not open | Remove `themeCollection` from `report.json`, redeploy, apply theme in Desktop | 10 min |
| RLS regression | Revert the role TMDL, redeploy, re-run impersonation tests | 20 min |

**Never** roll back by editing the deployed report in the service. The service copy
is overwritten by the next deployment and the fix is lost.

## 7. Access management

| Group | Role | Managed by |
|---|---|---|
| `SG-SalesAnalytics-Exec` | Viewer on app | Entra group |
| `SG-SalesAnalytics-Regional` | Viewer, RLS `RegionalVP` | Entra group, mapped by region |
| `SG-SalesAnalytics-Sales` | Viewer, RLS `Salesperson` | Entra group, mapped by rep |
| `SG-SalesAnalytics-Build` | Contributor on Dev/Test | Entra group |

RLS mapping is data-driven: `DimSalesperson[UserPrincipalName]` and
`DimRegion[VPUserPrincipalName]`. Joiners and leavers are handled by the HR feed;
no model edit is required.

## 8. Monitoring

| Signal | Where | Alert |
|---|---|---|
| Refresh failure | Semantic model → Refresh history | Teams webhook |
| Gate failure | `audit.BatchRun` where `Status = 'Failed'` | Email to data owner |
| Report load > 5s | Fabric metrics app | Investigate visual count and DAX |
| Dataset size > 100 MB | Workspace settings | Review cardinality and Auto Date/Time |
| Zero views for 7 days | Usage metrics | Adoption problem, not a technical one |

## 9. Change log template

```
Date:            2026-12-06
Change:          Added margin-bridge waterfall to page 1; corrected FY2027 bias figures
Gate:            10/10 PASS, 0 warnings
Test sign-off:   [name], RLS verified for 3 roles
Prod deploy:     [timestamp], refresh verified
Rollback point:  release/2026-11-29
```
