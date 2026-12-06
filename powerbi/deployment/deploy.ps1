<#
.SYNOPSIS
    Promote the Enterprise Sales Analytics PBIP to a Power BI / Fabric workspace.

.DESCRIPTION
    Validates the project, optionally publishes the semantic model and report to a
    target workspace, and triggers a refresh. Intended to be called by the
    deployment pipeline, not by hand - but it is safe to run by hand against Dev.

.PARAMETER Environment
    Dev | Test | Prod. Selects the workspace from deployment/environments.json.

.PARAMETER SkipValidation
    Skip the release gate. Only for hotfixes with written approval.

.EXAMPLE
    ./deploy.ps1 -Environment Test
#>
[CmdletBinding()]
param(
    [ValidateSet('Dev', 'Test', 'Prod')]
    [string]$Environment = 'Dev',

    [switch]$SkipValidation,

    [string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$configPath = Join-Path $PSScriptRoot 'environments.json'
if (-not (Test-Path $configPath)) { throw "Missing environment config: $configPath" }
$config = Get-Content $configPath -Raw | ConvertFrom-Json
$envCfg = $config.environments.$Environment
if (-not $envCfg) { throw "Environment '$Environment' is not defined in environments.json" }

Write-Host "=== Enterprise Sales Analytics | $Environment ===" -ForegroundColor Cyan
Write-Host "Workspace : $($envCfg.workspace)"
Write-Host "Model     : $($envCfg.dataset)"

# 1. Release gate -------------------------------------------------------------
if (-not $SkipValidation) {
    $python = Join-Path $Root '.venv/Scripts/python.exe'
    if (-not (Test-Path $python)) { $python = 'python' }
    Write-Host "`n[1/4] Running release gate..." -ForegroundColor Yellow
    & $python (Join-Path $Root 'tools/validate_project.py')
    if ($LASTEXITCODE -ne 0) { throw "Release gate failed. Deployment aborted." }
} else {
    Write-Warning "Release gate skipped. This must be justified in the change ticket."
}

# 2. Validate the PBIP entry point -------------------------------------------
Write-Host "`n[2/4] Checking PBIP structure..." -ForegroundColor Yellow
$pbip = Join-Path $Root 'Enterprise_Sales_Analytics.pbip'
$report = Join-Path $Root 'Enterprise_Sales_Analytics.Report/definition.pbir'
$model  = Join-Path $Root 'Enterprise_Sales_Analytics.SemanticModel/definition.pbism'
foreach ($f in @($pbip, $report, $model)) {
    if (-not (Test-Path $f)) { throw "Missing required artefact: $f" }
}
Write-Host "PBIP structure OK" -ForegroundColor Green

# 3. Deploy ------------------------------------------------------------------
Write-Host "`n[3/4] Publishing to $($envCfg.workspace)..." -ForegroundColor Yellow
if (Get-Command fabric-cicd -ErrorAction SilentlyContinue) {
    fabric-cicd deploy `
        --repository_directory $Root `
        --environment $Environment `
        --config_file (Join-Path $PSScriptRoot 'fabric-cicd-config.yml')
    if ($LASTEXITCODE -ne 0) { throw "fabric-cicd deployment failed." }
} else {
    Write-Warning "fabric-cicd not installed. Falling back to manual promotion:"
    Write-Host "  1. Open $pbip in Power BI Desktop"
    Write-Host "  2. Publish -> workspace '$($envCfg.workspace)'"
    Write-Host "  3. Then re-run this script to trigger the refresh"
    if ($Environment -eq 'Prod') {
        throw "Prod deployment requires fabric-cicd. Install it before promoting."
    }
}

# 4. Refresh -----------------------------------------------------------------
Write-Host "`n[4/4] Triggering refresh..." -ForegroundColor Yellow
if (Get-Command fabric-cicd -ErrorAction SilentlyContinue) {
    fabric-cicd refresh `
        --workspace $envCfg.workspace `
        --dataset $envCfg.dataset
} else {
    Write-Host "Trigger the refresh from the workspace UI (Semantic model -> Refresh now)."
}

Write-Host "`nDeployment to $Environment complete." -ForegroundColor Green
Write-Host "Post-deploy: verify page load, 3 RLS roles, and the revenue total against the warehouse." -ForegroundColor Cyan
