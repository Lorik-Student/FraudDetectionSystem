# Decisions

Add durable technical choices here.

## 2026-11-16: Use Python 3.13
- Decision: Use Python 3.13 as the project baseline.
- Reason: It matches the Docker image and is the current project target.

## 2026-12-21: Use Spark for batch work
- Decision: Use Spark for batch dataset preparation, training features, and aggregate statistics; keep Kafka for streaming.
- Reason: The user-approved Business & Technical Requirements (v1) selects Spark as decision B.

## 2026-12-17: Use the European credit card fraud dataset
- Decision: Target the public European credit card fraud dataset for the initial ingestion slice.
- Reason: The user selected this non-synthetic, labeled public dataset.

## 2026-12-17: Use JWT bearer authentication
- Decision: Protect transaction submission, transaction reads, and analytics with JWT bearer tokens; allow analyst self-registration.
- Reason: The user selected the JWT approach already present in the project work.

## 2026-12-17: Keep an optional submitter foreign key
- Decision: Store the submitting analyst UUID on API-created transaction events; use `ON DELETE SET NULL` so deleting an analyst preserves transaction history.
- Reason: Meet referential-integrity needs without assigning public dataset rows to fictional analysts.

## 2026-12-18: Use balanced Logistic Regression for fraud classification
- Decision: Use a scikit-learn Logistic Regression baseline with class balancing and a stratified holdout evaluation.
- Reason: The user selected the recommended supervised baseline for the required dataset classification feature.

## 2026-12-18: Use a restricted database role at runtime
- Decision: API and writer connect as `fraud_app`; Flyway and local pgAdmin keep the bootstrap database account.
- Reason: Limit runtime privileges while retaining migration and local administration access.

## 2026-12-19: Use Flyway as the database schema source of truth
- Decision: Define persisted PostgreSQL tables and constraints only in `db/migrations`. Keep `schemas/` for Pydantic API and Kafka validation contracts; do not maintain unused SQLAlchemy ORM mappings.
- Reason: Repositories use parameterized SQL with SQLAlchemy sessions, and Flyway applies the actual database schema. The unused user ORM mapping had already diverged from that schema.

## 2026-12-19: Balance commit work without altering authorship
- Decision: Use `git shortlog -sn` to guide future work toward teammates with
  fewer commits when practical. Attribute each commit to the teammate who
  actually made the change; use `scripts/commit_as.sh` explicitly, never as an
  automatic Git hook.
- Reason: Keep contributions balanced without misrepresenting authorship or rewriting shared history.

## 2026-12-21: Keep the demo bank as a separate simulated surface
- Decision: Present the marble-inspired customer payment experience as a separate Demo bank view; send its pseudonymous card tokens through the existing Kafka transaction path.
- Reason: It demonstrates the bank side of the stated simulation while keeping analyst monitoring legible. User-entered demo payments do not contain ULB's anonymized feature vector and therefore remain unscored.

## 2026-12-21: Check reported cards before model scoring
- Decision: The Kafka consumer batch-looks up active card tokens before invoking the classifier; active reports produce a block decision and reason.
- Reason: Reported-card rules must take precedence over probabilistic classification, and batch lookup avoids one query per event.

## 2026-12-21: Separate risk decisions from model evaluation predictions
- Decision: Store the model's evaluation prediction separately from operational `approve`, `review`, and `block` decisions; admin-configured score thresholds control operational decisions.
- Reason: Held-out model metrics retain their recorded operating point while the fraud team can tune live action thresholds.

Format:

```text
## YYYY-MM-DD: Title
- Decision:
- Reason:
```
