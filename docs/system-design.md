# System analysis and design

## Problem and objectives

Credit card fraud is a binary classification problem: given a transaction and
its available features, classify it as fraudulent or legitimate. This project
uses the public ULB / Worldline dataset, which contains anonymized features and
a source label. The system keeps that historical source label separate from
its own prediction so model results can be evaluated honestly.

The system aims to:

1. Ingest the documented public transaction dataset and analyst submissions.
2. Validate and route bad events for review instead of silently dropping them.
3. Store valid transactions once, even if Kafka replays an event.
4. Classify compatible transactions and preserve the prediction separately
   from the dataset label.
5. Let analysts inspect transaction records and summary indicators.

The dataset is highly imbalanced: 492 fraud labels among 284,807 rows in the
recorded copy. Accuracy alone is therefore not a useful measure of detector
quality; see [performance and testing evidence](performance.md).

## Actors

| Actor | Responsibilities |
|---|---|
| Analyst | Registers, signs in, submits transactions, views records, filters source labels, and reviews summary counts. |
| Dataset operator | Downloads the documented CSV and starts its Kafka producer. In the demo this is a group member using the CLI. |
| Validation consumer | Checks event shape and field values; sends accepted and rejected events to separate Kafka topics. |
| Storage writer | Persists validated events and ignores duplicate event IDs. |
| Analyst API | Applies authentication and request validation, publishes submissions, and reads PostgreSQL records. |

The project has one human role, analyst. Internal consumers are service
actors, not user accounts.

## Logical and physical architecture

```mermaid
flowchart LR
  CSV[Public dataset CSV] --> DP[Dataset producer]
  UI[React dashboard] --> API[FastAPI routes]
  API -->|analyst submissions| IN[(Kafka: transactions)]
  DP --> IN
  IN --> VC[Validation consumer]
  VC -->|valid| VT[(transactions.validated)]
  VC -->|invalid| RT[(transactions.rejected)]
  VT --> SW[Storage writer]
  SW --> DB[(PostgreSQL)]
  API -->|reads and summary queries| DB
  DB --> API
  API --> UI
```

Docker Compose is the physical local deployment. It runs the API, React/Vite
dashboard, Kafka broker, validation consumer, storage writer, PostgreSQL,
Flyway migration job, and pgAdmin. Kafka messages use JSON. The database is the
durable record store; Kafka topics separate intake, accepted, and rejected
events.

## Data model

- `users.uuid` identifies an analyst. Username and email are unique.
- `transactions.id` is the row primary key; `event_id` is unique so replays
  cannot create duplicate rows. A replay can refresh only a changed non-null
  model prediction; other stored fields remain unchanged.
- `transactions.submitted_by_user_id` optionally references `users.uuid`.
  Dataset rows have no fictional submitter; deleting an analyst nulls this
  reference and preserves transaction history.
- Dataset-only values (`features`, `relative_time_seconds`,
  `actual_is_fraud`) are nullable for API-submitted transactions.
- `actual_is_fraud` is source truth. `is_fraud` is the system prediction.
- Feature vectors are kept together as JSONB because V1–V28 are one fixed
  dataset feature map and public records have no matching account or merchant
  identifiers. User identity remains a separate relational entity.

Amounts, relative time, IDs, and event uniqueness have database constraints.
API request schemas enforce stricter requirements for analyst submissions.
Flyway migrations in `db/migrations` are the sole source of truth for
persisted PostgreSQL structure. Pydantic models in
`backend/frauddetectionsystem/schemas` validate API and Kafka data; they are
not database mappings. Repositories use parameterized SQL through SQLAlchemy
sessions, so the project does not maintain a parallel ORM model layer.

## Technology choices

| Technology | Reason |
|---|---|
| FastAPI + Pydantic | JSON API with server-side validation and generated OpenAPI docs. |
| Apache Kafka | Separates intake, validation, rejection, and storage into independently understandable stream stages. |
| PostgreSQL + Flyway | Relational constraints and durable queries; schema changes are versioned and reproducible. |
| React + Vite | Small browser dashboard for protected tables, filters, and summary counts. |
| Docker Compose | Gives group members a repeatable local environment without a cluster. |
| scikit-learn Logistic Regression | User-selected, interpretable supervised baseline for the labeled dataset; class balancing addresses label imbalance. |

Spark, Kubernetes, and CI/CD are not in the current runtime. The attached
course PDF's wording about whether Spark is additional to Kafka is ambiguous;
its later statement that Kubernetes and CI/CD are universal requirements is
recorded in [the specification audit](specification-audit.md). Do not claim
those are implemented until deployment artifacts and checks exist.

## Quality requirements and limits

| Area | Current measure or design | Limit |
|---|---|---|
| Security | JWT bearer access, Argon2 password hashes, Pydantic validation, bound SQL parameters, secrets from `.env`, and a separate `fraud_app` runtime account. | Flyway and pgAdmin retain the local bootstrap admin account; the API and writer do not use it. |
| Reliability | Invalid records go to a reject topic. Consumers commit after downstream publication/storage. Unique event IDs make replayed inserts idempotent. | One local Kafka broker and one partition have no broker failover and limit parallelism. |
| Performance | Index and dataset-transform timings are recorded in `performance.md`. | Timings are local single-run measurements; no end-to-end Kafka-to-PostgreSQL throughput or production capacity claim is made. |
| Maintainability | Routes, services, repositories, schemas, consumers, and Flyway migrations are separate. Python dependencies are locked in `uv.lock`. | The project is a teaching/demo deployment; no CI workflow is present yet. |
| Privacy | Dataset features are anonymized; API errors and Kafka rejects omit submitted payloads. | Analysts should avoid submitting real cardholder data to the local demo. |

## Model plan

Train a scikit-learn pipeline that scales `Amount` and the 28 anonymized
features before fitting balanced Logistic Regression. `Class` is the target,
never an input feature. Split rows stratified into 70% training, 10% validation,
and 20% test. Select the threshold by fraud-class F1 on validation, then report
precision, recall, F1, confusion matrix, and average precision once on the
untouched test set. See [the recorded evaluation](model-evaluation.md).

The model can score records with this dataset-compatible feature vector.
Account/merchant-only API events do not contain those features and remain
unclassified; the API accepts V1–V28 when callers have them. The anonymized
dataset does not show how this model performs on real card traffic.
