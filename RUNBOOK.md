# Production Runbook — Resume Matcher AI

## 1. Overview

This runbook describes operational monitoring, drift detection, troubleshooting, and emergency rollback procedures for Resume Matcher AI.

Current model version: `hybrid-v1.0`

The system is a **human-in-the-loop decision-support tool**. Human recruiter review is mandatory. It must never automatically reject candidates.

## 2. System Requirements

- Python 3.12
- Project virtual environment
- FastAPI
- Uvicorn
- Required project dependencies installed

## 3. Production Drift Alerts

The following thresholds are proposed operational monitoring targets.

| Metric | Alert threshold | Monitoring window |
|---|---|---|
| Unknown skill rate | Greater than 15% | 1 day, minimum 100 resumes |
| Score Population Stability Index (PSI) | Greater than 0.20 | 7 days, minimum 200 records |
| API p95 latency | Greater than 200 ms | 5 minutes, minimum 100 requests |

### Alert Response

**Unknown skill rate above 15%**
- Review recently submitted resumes.
- Identify missing skill aliases.
- Check whether new industry skills need taxonomy updates.
- Test taxonomy changes before release.

**Score PSI above 0.20**
- Investigate changes in candidate score distribution.
- Check ranking weights and taxonomy changes.
- Compare current scores with the baseline dataset.
- Request human review before accepting model changes.

**p95 latency above 200 ms**
- Inspect application logs.
- Check CPU and memory usage.
- Investigate slow ranking operations.
- Activate deterministic fallback if required.

**Implementation limitation:** These thresholds are operational targets. Automated drift-monitoring instrumentation and alert delivery are not yet implemented. Do not claim that alerts are actively monitored until that functionality exists.

## 4. Emergency Rollback Procedure

### Objective

Switch from hybrid ranking to deterministic skill-overlap ranking while keeping the basic matching API available.

The environment variable `MATCHER_MODE` supports:

- `hybrid`: Normal hybrid ranking.
- `deterministic_only`: Emergency skill-overlap fallback.

### Step 1 — Stop the Running API

Press:

`Ctrl + C`

### Step 2 — Activate Deterministic Fallback

In PowerShell:

```powershell
$env:MATCHER_MODE = "deterministic_only"
```

### Step 3 — Restart the API

```powershell
uvicorn src.matcher.api.main:app --host 0.0.0.0 --port 8000
```

### Step 4 — Verify System Health

Open another PowerShell terminal and run:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
```

Expected result:

- Status should be `ok`.
- Model version should be `hybrid-v1.0`.

### Step 5 — Verify Resume Matching

Submit a valid test request to:

`POST /api/v1/match`

Confirm:

- HTTP response is successful.
- Score is between 0 and 100.
- Matched and missing required skills are returned.
- Feedback is generated.
- Safety flags are present.

### Step 6 — Confirm Fallback Mode

Check the application environment:

```powershell
$env:MATCHER_MODE
```

Expected value:

`deterministic_only`

The fallback uses skill overlap instead of the hybrid TF-IDF ranking component. Offline feedback remains available.

## 5. Restore Normal Operation

After investigating and resolving the incident:

1. Stop the API with `Ctrl + C`.
2. Restore hybrid mode:

```powershell
$env:MATCHER_MODE = "hybrid"
```

3. Restart the API using the Uvicorn command.
4. Verify `/healthz`.
5. Run the API and regression tests.

Note: The mode is read from the environment for each matching request. Changing the variable in another PowerShell process does not change the environment of an already running server.

## 6. Regression Testing

Run the complete test suite:

```powershell
python -m pytest tests -v
```

Expected current baseline:

`78 passed`

Investigate any failures before deploying changes.

## 7. Incident Management

For every incident, document:

- Incident date and time.
- Observed symptoms.
- Affected model version.
- Alert or failure details.
- Rollback activation time.
- Root cause.
- Corrective actions.
- Regression test results.

## 8. Human Oversight

Resume Matcher AI provides ranking assistance only.

- Recruiters must review candidate resumes.
- Scores must not be treated as final hiring decisions.
- No candidate may be automatically rejected solely because of a model score.
- Synthetic evaluation results must not be presented as proof of production performance or fairness.

## 9. Operational References

- FastAPI: https://fastapi.tiangolo.com/
- Uvicorn: https://www.uvicorn.org/
- Pytest: https://docs.pytest.org/en/stable/
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework/ai-risk-management-framework"> 