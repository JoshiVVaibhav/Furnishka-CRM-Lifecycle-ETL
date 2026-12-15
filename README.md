# Furnishka CRM Lifecycle ETL

A repeatable Python/Pandas ETL pipeline for the five synthetic CRM CSV extracts.
It cleans and validates records, quarantines every rejected row with reasons,
scores and routes valid leads, loads a SQLite snapshot, creates one CSV queue per
team, and runs five SQL analytics queries. The assignment's fixed as-of date is
**2026-11-16**.

## Setup and run

From the project directory in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.main
python -m pytest -v
```

Use Python 3.9 or newer. The existing `venv` can be activated instead of
creating `.venv`. The pipeline reads
`crm_lifecycle_etl/data/raw/` and writes generated deliverables to `outputs/`.
To override source/output directories:

```powershell
python -m src.main --data-dir "C:\path\to\raw" --output-dir "C:\path\to\outputs"
```

For the already-created environment, run `.\venv\Scripts\Activate.ps1` first,
then use the same `python -m src.main` and `python -m pytest -v` commands.

Generated files include `crm_lifecycle.sqlite`, `quarantine.csv`,
`pipeline.log`, one CSV per team in `team_queues/`, and executed SQL result CSVs
in `analytics_results/`. Source CSV files are only read, never modified.
Repeated runs replace the current snapshot and generated outputs rather than
adding duplicate database rows.

## Submission

The assignment requires a separate private GitHub repository. Do not publish
this solution or its data publicly, and do not push it to the assignment's
source repository. Add the reviewer as a collaborator before submitting.

## Implementation notes

- Lifecycle rules and open business questions: [docs/lifecycle_design.md](docs/lifecycle_design.md)
- Cleaning, scoring, operations and rule-version decisions: [docs/decisions.md](docs/decisions.md)
- SQL metrics and definitions: [sql/analytics.sql](sql/analytics.sql)

The weighted score uses company size, software industry, referral/partner
source, recent activities and open opportunities. Active high-severity support
and customer contract events take routing precedence over prospect qualification.
Each route records its team, priority and human-readable reason.
