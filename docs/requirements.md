# Functional requirements

| ID | Requirement | Acceptance check | Current evidence |
|---|---|---|---|
| FR-1 | An analyst can register, log in, read and update their profile, and delete their account. | Registration returns 201; valid login returns a bearer token; profile CRUD succeeds; a deleted user's token returns 401. | `docs/testing.md` |
| FR-2 | An authenticated analyst can submit a transaction with a positive finite amount and nonblank account and merchant. | Valid request returns 202 and publishes to `transactions`; invalid request returns 422 without echoing submitted values. | `tests/test_api.py`; API smoke check |
| FR-3 | The validator routes valid events to `transactions.validated` and invalid or incomplete events to `transactions.rejected`. | Test valid JSON, malformed JSON, missing fields, and extra fields; confirm the destination topic and rejection details. | `tests/test_consumer.py` |
| FR-4 | The storage consumer persists validated transactions without duplicate rows. | Insert a valid event, replay its event ID, and confirm one row remains. A replay may refresh only a changed non-null prediction. SQL uses bound parameters. | `tests/test_consumer.py`; writer uses `ON CONFLICT` |
| FR-5 | An authenticated analyst can browse, filter, paginate, and inspect transactions, and view summary statistics and a time series. | Confirm total-aware pagination, source-label, amount and time filters, detail 404 for an unknown event, summary counts, time-series buckets, and 401 without a bearer token. | `tests/test_transactions.py`; transaction API |
| FR-6 | The processing stage produces a fraud prediction separate from the dataset's source label. | Evaluate the selected model on held-out data; report precision, recall, F1, confusion matrix, average precision, and limits. | `docs/model-evaluation.md`; `tests/test_fraud_model.py` |
| FR-7 | An authenticated analyst can view held-out model performance. | Confirm the API returns the recorded source, split, threshold, precision, recall, and confusion matrix. | `tests/test_api.py`; `docs/model-evaluation.json` |

The OpenML dataset has an `actual_is_fraud` source label. It is ground truth
for evaluation, not a live prediction. `is_fraud` represents the system
prediction and is populated for events with the complete model feature set.

## Data model

- `transactions.id` is the primary key; `event_id` is unique for Kafka replay deduplication.
- `transactions.submitted_by_user_id` references `users.uuid`. It is null for public dataset rows and set null if an analyst account is deleted, preserving transaction history.
- Amount and relative-time constraints accept the dataset's zero amounts while API validation still requires a positive amount.
- Dataset-only columns (`relative_time_seconds`, `features`, `actual_is_fraud`) are nullable for manually submitted events. Prediction and source label remain separate.
