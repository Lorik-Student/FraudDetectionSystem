# Verification

## Automated checks

Run the backend checks from the repository root:

```bash
uv run ruff check backend/frauddetectionsystem tests
uv run pytest -q
```

The test cases cover valid, malformed, incomplete, and extra-field Kafka
records; dataset conversion and mapping; duplicate-safe parameterized storage;
unknown submitter references; positive transaction input and non-sensitive
errors; reject messages without raw transaction values; password hashing; JWT
claims; and both transaction-list filter query shapes. On 2026-12-17,
`pytest -q` completed with 23 passed and 7 validation subtests. The Compose
smoke checks below were recorded before model inference was added; refresh the
live pipeline counts before treating them as current prediction results.

| Input case | Expected | Actual |
|---|---|---|
| Malformed bytes `not-json` | Rejected as `invalid_json` | Rejected; test passed |
| Event missing `event_id`, amount, and time | Rejected with field errors | Rejected; test passed |
| Invalid event containing a private account marker | Rejected without raw payload | Rejected without marker; test passed |
| Invalid Kafka event with a private test marker | Routed to `transactions.rejected` without raw payload | Routed; marker absent and field/type diagnostics present |
| API amount is zero, negative, NaN, or infinite | Rejected with 422 | All five amount cases rejected; tests passed |
| API account or merchant is whitespace-only | Rejected with 422 | Both fields rejected; tests passed |
| Valid event with an extra field | Rejected | Rejected; test passed |
| Dataset row with amount `0` and `Class=1` | Accepted and labeled fraud | Accepted; test passed |
| Valid event references an unknown analyst UUID | Sent to reject topic | Live Compose rejection; unit test passed |
| Replayed dataset event IDs | One stored row per event ID | 284,810 rows and 284,810 distinct IDs after replay |
| Valid event through rebuilt Kafka consumers | Stored once with separate null source/prediction labels | Stored; both labels null; temporary row removed |
| API/writer with restricted database role | Auth/profile CRUD and Kafka storage work; runtime role is not superuser | CRUD, submit/detail, deletion, FK nulling passed; role `rolsuper=false`; test records removed |

Build the dashboard with:

```bash
cd frontend
npm ci
npm run build
```

On 2026-12-17, the production build completed successfully with Vite 8.4.4.

## Compose smoke checks

These results came from an isolated fresh database on 2026-12-17:

| Check | Expected | Actual |
|---|---|---|
| OpenAPI document | HTTP 200 | HTTP 200 |
| Dashboard root | HTTP 200 | HTTP 200 |
| Dashboard `/api` proxy to OpenAPI | HTTP 200 | HTTP 200 |
| Dashboard `/api/analytics/summary` without bearer token | HTTP 401 | HTTP 401 |
| Analytics without bearer token | HTTP 401 | HTTP 401 |
| Authenticated summary | HTTP 200 with stored source counts | HTTP 200: 284,810 total, 284,807 labeled, 492 fraud, 0 predicted |
| Transaction list, all / fraud / legitimate labels, `limit=5` | HTTP 200 with up to 5 rows | HTTP 200 with 5 rows for each filter |
| Detail lookup for unknown UUID | HTTP 404 | HTTP 404 |
| Register, login, read, update, delete user | 201, 200, 200, 200, 204 | 201, 200, 200, 200, 204 |
| Use token after deleting its user | HTTP 401 | HTTP 401 |
| Transaction submitter foreign key | Stored transaction references analyst; delete preserves transaction and clears reference | FK link true; user delete 204; FK reference null |
| Negative amount with bearer token | HTTP 422; no submitted values in error | HTTP 422; marker and amount absent |
| Valid transaction through API, Kafka, PostgreSQL, detail read | 202, then HTTP 200 with no prediction | 202, then HTTP 200 with both labels null |

Smoke tests used and removed temporary accounts and a temporary transaction.
Kafka dataset ingestion stored all 284,807 unique dataset rows. After both consumer groups
reached zero lag, the isolated database showed 284,810 total rows (three manual
API demo rows), 284,810 distinct event IDs, 284,807 source-labeled rows, 492
source-labeled fraud rows, 1,825 zero-amount rows, and zero predicted rows.
The producer replayed the source twice; unique `event_id` constraints kept
storage idempotent. Counts describe the isolated test database, not a clean
database with no manual demo rows.
