# Discoveries

Add useful project facts here.

Format:

```text
## YYYY-MM-DD: Title
- Fact:
- Source:
```

## 2026-11-22: Python package layout
- Fact: The Python package is under `backend/`, and `uv_build` uses `module-root = "backend"`.
- Source: `pyproject.toml`, `DockerFile`, and `backend/frauddetectionsystem/`

## 2026-12-17: Transaction API input constraints
- Fact: The transaction request model requires positive finite amounts and nonblank account and merchant strings.
- Source: `backend/frauddetectionsystem/api.py`

## 2026-12-17: Kafka validation topics
- Fact: `transaction-consumer` reads `transactions`, routes valid records to `transactions.validated`, and routes invalid records with validation details to `transactions.rejected`.
- Source: `backend/frauddetectionsystem/consumer.py`, `docker-compose.yml`

## 2026-12-17: Transaction storage
- Fact: `transaction-writer` stores validated Kafka events in PostgreSQL; `event_id` is unique so replayed messages do not create duplicate rows.
- Source: `db/migrations/V2__prepare_transaction_storage.sql`, `backend/frauddetectionsystem/storage.py`

## 2026-12-17: Kafka local topics and consumer offsets
- Fact: Single-broker Compose needs `KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1`; `kafka-init` creates all pipeline topics before consumers start.
- Source: `docker-compose.yml`

## 2026-12-17: Dashboard API access
- Fact: The React dashboard uses a Vite same-origin `/api` proxy; JWTs stay in `sessionStorage` and transaction endpoints require bearer auth.
- Source: `frontend/vite.config.js`, `frontend/src/App.jsx`, backend routers

## 2026-12-17: ULB dataset edge values
- Fact: The downloaded ULB data has 1,825 zero-amount rows and quotes nominal labels in ARFF data rows; retain both during conversion and validation.
- Source: OpenML 1597 local copy, `data/raw/creditcard.csv`; `dataset_download.py`

## 2026-12-17: Dataset transform measurement
- Fact: Local CSV read, validation, ID generation, and feature mapping processed 284,807 rows in 6.674 seconds; this excludes Kafka and PostgreSQL.
- Source: `docs/performance.md`, `scripts/measure_dataset_transform.py`

## 2026-12-17: Full dataset ingest verification
- Fact: The isolated database stored 284,807 labeled dataset rows with 492 fraud labels and 1,825 zero-amount rows; `count(*)` matched `count(DISTINCT event_id)` during duplicate replay.
- Source: isolated Compose database query; `docs/testing.md`

## 2026-12-17: Transaction listing indexes
- Fact: V5 adds an ordered covering index and a partial index for fraud-label filtering; measured first-page ID queries dropped from 1,254 ms to 0.37 ms unfiltered and 556 ms to 67 ms for frauds on the isolated dataset.
- Source: `db/migrations/V5__index_transaction_listing.sql`, `docs/performance.md`

## 2026-12-17: Submitter reference handling
- Fact: V6 links manually submitted transactions to the analyst; deleting an analyst nulls that reference. The writer sends unknown user references to the rejected topic and commits the batch.
- Source: `db/migrations/V6__link_transactions_to_submitters.sql`, `backend/frauddetectionsystem/storage.py`, `tests/test_consumer.py`

## 2026-12-17: Rejection messages omit raw payloads
- Fact: Kafka rejection records retain validation field/type diagnostics and omit the submitted transaction payload.
- Source: `backend/frauddetectionsystem/consumer.py`, `backend/frauddetectionsystem/storage.py`, `tests/test_consumer.py`

## 2026-12-21: Analyst monitor data endpoints
- Fact: Authenticated transaction reads support source-label, amount, and timestamp filters with total-aware pagination; summary, hourly time series, and held-out model report endpoints support the dashboard.
- Source: `backend/frauddetectionsystem/routers/transactions_router.py`, `backend/frauddetectionsystem/repositories/transactions.py`, `backend/frauddetectionsystem/services/model_performance.py`

## 2026-12-21: Card reports and alert review
- Fact: Migration V9 adds token-only card reports, transaction decision and score columns, and analyst alert review fields. The consumer looks up active report tokens before scoring; alert endpoints expose only unreviewed review/block decisions.
- Source: `db/migrations/V9__add_risk_triage.sql`, `backend/frauddetectionsystem/consumer.py`, `backend/frauddetectionsystem/routers/cards_router.py`, `backend/frauddetectionsystem/routers/transactions_router.py`

## 2026-12-21: Live risk settings
- Fact: Admins can update review/block thresholds and manage analyst/admin roles. The consumer reads the current thresholds once per Kafka batch; `is_fraud` remains the model's evaluation-threshold prediction.
- Source: `backend/frauddetectionsystem/routers/settings_router.py`, `backend/frauddetectionsystem/consumer.py`, `scripts/promote_admin.py`
