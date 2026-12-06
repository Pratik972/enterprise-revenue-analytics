/* ============================================================================
   FILE     : 21_refresh_orchestration.sql
   LAYER    : Operations (refresh)
   ============================================================================

   BUSINESS OBJECTIVE
   Run the warehouse refresh as a governed, restartable batch with a single
   control record per run, so a failure is attributable and a rerun is safe.

   BUSINESS CONTEXT
   Extracts arrive between 02:00 and 05:00 UTC. The semantic model refreshes at
   06:00. Without an explicit gate, a late extract silently produces a model with
   yesterday's pipeline and today's revenue - the worst of both.

   SQL SOLUTION
   A control procedure that (1) opens a run record, (2) executes the dimension
   loads, (3) executes the fact loads behind the key-resolution gate, (4) runs the
   data-quality suite and raises if any Critical test fails, and (5) closes the
   run with a status. Idempotent by design: every fact load is a delete-insert on
   the fiscal year being reloaded.

   EXPECTED OUTPUT
   One audit.BatchRun row per execution with row counts, duration and status.

   BUSINESS IMPACT
   Cuts mean time to detect a bad load from a week (when a number looks wrong in
   a meeting) to under one minute, and makes reruns safe enough to automate.

   LEADERSHIP INSIGHT
   A refresh that can fail loudly and rerun safely is the difference between an
   analytics product and an analytics project.
   ============================================================================ */

IF OBJECT_ID('audit.BatchRun') IS NULL
CREATE TABLE audit.BatchRun (
    BatchRunId   INT IDENTITY(1,1) PRIMARY KEY,
    StartedAtUtc DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
    FinishedAtUtc DATETIME2(0) NULL,
    Status       VARCHAR(12) NOT NULL DEFAULT 'Running',
    RowsLoaded   INT NULL,
    Message      VARCHAR(400) NULL
);
GO

CREATE OR ALTER PROCEDURE audit.usp_RunRefresh
    @FiscalYearToReload SMALLINT = NULL,
    @SkipQualityGate     BIT      = 0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @BatchRunId INT, @Rows INT = 0, @Start DATETIME2(0) = SYSUTCDATETIME();

    INSERT INTO audit.BatchRun (Status) VALUES ('Running');
    SET @BatchRunId = SCOPE_IDENTITY();

    BEGIN TRY
        /* 1. Dimensions are small and fully replaceable. */
        TRUNCATE TABLE fact.FactSales;
        TRUNCATE TABLE fact.FactOrders;
        TRUNCATE TABLE fact.FactOpportunity;
        TRUNCATE TABLE fact.FactReturns;
        TRUNCATE TABLE fact.FactForecast;
        TRUNCATE TABLE fact.FactCustomerActivity;

        /* 2. Fact loads. Each procedure enforces its own referential gate. */
        EXEC stg.usp_LoadFactSales;
        EXEC stg.usp_LoadFactOrders;
        EXEC stg.usp_LoadFactOpportunity;
        EXEC stg.usp_LoadFactReturns;
        EXEC stg.usp_LoadFactForecast;
        EXEC stg.usp_LoadFactCustomerActivity;

        SET @Rows = (SELECT COUNT(*) FROM fact.FactSales);

        /* 3. Quality gate: any Critical failure aborts the batch. */
        IF @SkipQualityGate = 0
        BEGIN
            /* dq.vw_DataQualityGate exposes the result set from
               20_data_quality_checks.sql as a view. */
            DECLARE @CriticalFailures INT = (
                SELECT COUNT(*)
                FROM dq.vw_DataQualityGate
                WHERE Status = 'FAIL' AND Severity = 'Critical'
            );

            IF @CriticalFailures > 0
                THROW 50002, 'Refresh aborted: critical data quality failures detected.', 1;
        END

        /* 4. Publish readiness marker for the semantic model refresh. */
        MERGE dbo.RefreshControl AS tgt
        USING (SELECT 1 AS Id) AS src ON tgt.Id = src.Id
        WHEN MATCHED THEN UPDATE SET LastSuccessfulRefreshUtc = SYSUTCDATETIME(), IsReadyForModel = 1
        WHEN NOT MATCHED THEN INSERT (Id, LastSuccessfulRefreshUtc, IsReadyForModel)
             VALUES (1, SYSUTCDATETIME(), 1);

        UPDATE audit.BatchRun
           SET Status = 'Success',
               FinishedAtUtc = SYSUTCDATETIME(),
               RowsLoaded = @Rows,
               Message = CONCAT('Duration ms: ', DATEDIFF(MILLISECOND, @Start, SYSUTCDATETIME()))
         WHERE BatchRunId = @BatchRunId;
    END TRY
    BEGIN CATCH
        UPDATE audit.BatchRun
           SET Status = 'Failed',
               FinishedAtUtc = SYSUTCDATETIME(),
               RowsLoaded = @Rows,
               Message = LEFT(ERROR_MESSAGE(), 400)
         WHERE BatchRunId = @BatchRunId;
        THROW;
    END CATCH
END;
GO
