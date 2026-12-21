# Course specification audit

**Source:** `Kërkesat teknike_Sistemet e procesimit të të dhënave Dizajnuese.pdf`
**Audited:** 2026-12-18

This compares the repository with the attached course specification. The PDF's
instructions are treated as project acceptance criteria, not as authorization
to add new technologies.

## Findings

| PDF section | Status | Evidence and remaining gap |
|---|---|---|
| 2.1 Problem and requirements | Mostly satisfied | `docs/requirements.md` has six testable functional requirements; `docs/system-design.md` now explains problem context, objectives, the analyst actor, and nonfunctional requirements. Service actor roles are documented there. |
| 2.2 Architecture | Mostly satisfied | `docs/system-design.md` now gives a logical data-flow diagram, physical Compose components, responsibilities, and technology rationale. Team members still need to be able to defend those choices. |
| 2.3 Data model and management | Mostly satisfied | PostgreSQL migrations define keys, constraints, a submitter FK, and separate users/transactions. The public dataset source, format, volume, and preparation are documented. Analyst profile create/read/update/delete and transaction create/read have live evidence. Transaction update/delete are absent; if CRUD is expected for the core transaction entity, add those operations. Also add an ER diagram or concise normalization rationale. |
| 2.4 Data processing | Mostly satisfied | Kafka ingestion, validation, rejection, transformation, deduplication, storage, filtering, summary aggregation, and class-balanced Logistic Regression inference are implemented. Held-out model evaluation is documented in `docs/model-evaluation.md`. The PDF names Spark and Kafka as advanced processing technologies; Kafka is implemented, while Spark remains deferred, so whether both are expected needs clarification. |
| 2.5 APIs and integration | Satisfied | FastAPI JSON endpoints validate requests, return structured errors, protect reads with JWT, and communicate with Kafka and PostgreSQL. Automated and live smoke evidence is in `docs/testing.md`. |
| 2.6 Security and integrity | Mostly satisfied | Server-side validation, parameterized SQL, `.env` configuration, JWT/Argon2, non-sensitive errors, and payload-free rejects are present. V7 creates a restricted `fraud_app` account for the API/writer; Flyway retains the bootstrap account. Live CRUD and Kafka-to-PostgreSQL checks passed with the runtime role, and PostgreSQL reports it is not a superuser. `.env` is ignored by Git. |
| 2.7 Performance and reliability | Satisfied with stated limits | V5 indexes were measured before/after and dataset transformation was timed in `docs/performance.md`. `docs/system-design.md` documents the single-broker/single-partition bottleneck and lack of an end-to-end throughput claim. |
| 2.8 Testing and verification | Mostly satisfied | Automated tests cover normal, invalid, edge, duplicate, security, query, and model inference cases; live Compose checks cover CRUD, API access, Kafka, PostgreSQL, and the dashboard. Expected/actual evidence is recorded in `docs/testing.md`. Refresh live prediction counts after a full dataset replay. |
| 2.9 Analytics and visualization | Mostly satisfied | The dashboard has summary indicators, source-label filters, a transaction table, and separate source-label and prediction columns. Dataset and model limits are documented. |
| 2.10 Setup and automation | Partial | Python 3.13, `uv.lock`, Docker Compose, Flyway, and a fresh-clone quick start are present. No CI/CD workflow or Kubernetes files exist. The PDF calls CI/CD and Kubernetes universal requirements; this is a substantial addition that conflicts with the earlier instruction to avoid unneeded technology, so confirm with the group/instructor before adding them. |
| Deliverables, defense, and integrity | Partial / not verifiable here | Source code and runnable demo evidence exist. No presentation deck is in the repository. The PDF gives a 2027-01-08 deadline. The group must prepare the presentation/live defense, document contributions and AI use as required by the course, and be able to explain the implementation. |

## Current conclusion

The system is runnable and demonstrates the core streaming data path and a
trained fraud-classification baseline. Remaining gaps include deciding whether
Spark is required, confirming whether CI/CD and Kubernetes are required, and
adding transaction update/delete only if CRUD is required for transactions.
The PDF also expects presentation and defense deliverables outside the
repository. Confirm technology requirements with the instructor before adding
large new deployment components.

The group selected class-balanced Logistic Regression; its evaluation and
limits are documented in `docs/model-evaluation.md`.
