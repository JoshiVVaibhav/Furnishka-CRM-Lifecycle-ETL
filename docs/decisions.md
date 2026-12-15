# Implementation decisions

## Cleaning and validation

- Source CSVs are read as text; transformations happen in memory and never
  modify the raw extracts. Trim whitespace, lowercase email addresses, normalize
  recognized country aliases, title-case categorical values, and retain every
  original input field as `raw_<field>` for quarantine auditing.
- ISO dates are parsed explicitly as year-month-day; slash and abbreviated-
  month dates use day-first parsing for the documented `DD/MM/YYYY` and
  `DD-Mon-YYYY` formats. Unparseable required dates are rejected. Future
  activity, lead creation, order and ticket dates are rejected relative to the
  fixed assignment date. Future opportunity dates are valid unless the
  opportunity is already marked closed.
- Dollar signs and thousands separators are removed before numeric conversion.
  Negative or unparseable amounts are quarantined. Zero is retained because the
  source does not establish that zero-valued records are impossible.
- Email is required and must have a plausible address shape. Phone is optional;
  if supplied, it is normalized to digits (and optional leading plus) and must
  contain 8–15 digits. The phone rule is intentionally conservative and merits
  a regional-number policy before production use.
- Missing required values, invalid enums/dates/amounts, and duplicate primary
  keys are recorded as all applicable reasons. The first source occurrence of
  a repeated key is the deterministic canonical row; every later occurrence
  is quarantined. If that first row fails validation, later rows are not
  promoted silently, and its children are quarantined as unattachable. Confirm
  this duplicate precedence with the CRM owner before production.
- A child row is valid only if its lead row passed validation. Child rows linked
  to rejected/ambiguous leads are quarantined explicitly, ensuring the SQLite
  foreign keys stay valid and relationships are never silently severed.

## Scoring and routing

Score adds company-size points (5 for 50–199 employees, 10 for 200–999,
20 for 1,000+), 8 for Software, 5 for Referral/Partner, recent activity points
(Demo Request 25, Meeting 15, Call/Form Submit 10, Web Visit 2, Email Open 1,
capped at 40), and 20 for an open opportunity. Final score is capped at 100.
Only activities in the 30 days ending on the fixed as-of date count.

Routing follows the precedence in `lifecycle_design.md`. It is deterministic;
no random assignment or current-system date is used. Rule version `1.0` is
stored alongside each current lead route.

## Quarantine, loading and repeat runs

`outputs/quarantine.csv` contains the cleaned columns, original `raw_*` fields,
dataset name and semicolon-separated rejection reasons. All five valid datasets
are loaded into SQLite with primary and foreign keys. Each run transactionally
replaces the current snapshot, so rerunning the same inputs does not multiply
rows. Team work queues are regenerated from that same validated snapshot.

## Production scheduling and bad-run detection

Schedule the pipeline nightly after CRM exports have landed, using an
orchestrator (for example Airflow or a managed scheduler) with a fixed
run-date parameter. Alert on a non-zero process exit, missing/empty source
files, unexpected row-count deltas, high quarantine rate, zero valid leads,
foreign-key violations, or missing/empty work-queue outputs. Persist run
counts, status, source timestamps and rule version in an operational run
registry; use retries only for transient I/O/database errors.

## Introducing rule changes

For production history, store each daily lead-stage assignment as an immutable
snapshot keyed by `snapshot_date`, `lead_id` and `rules_version`; publish a new
version for changed rules and apply it only to new snapshots. Do not update
prior snapshots. This assignment's simple SQLite table is deliberately a
replaceable **current snapshot**, so it demonstrates idempotency but does not
pretend to retain history. A production extension would add the immutable
snapshot table and versioned rule configuration before deploying rule changes.
