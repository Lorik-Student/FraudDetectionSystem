# Business and technical requirements (v1)

Deadline: 2027-01-08. Scope is sized for about 2.5 weeks.

## Problem and mission

Stolen or misused cards cause fast financial loss, and a bank's fraud team
cannot manually review every payment. The system helps a simulated bank's
fraud team spot suspicious payments within seconds, decide what to do, and
understand why. A held-out portion of a public labeled dataset is replayed as
a live stream; labels stay hidden from the scoring path.

## Actors

| Actor | Role |
|---|---|
| Fraud analyst | Monitors transactions, reviews alerts, reports stolen cards. |
| Admin | Analyst capabilities plus user and decision-threshold management. |
| Simulated bank | `producer.py` sends transactions and creates `transaction_id` and `card_id`. |

## Functional requirements

Priority: M = must, S = should, C = could.

| ID | Requirement | Pri. |
|---|---|---|
| FR1 | Ingest Kafka transactions, validate types, ranges, and required fields, and reject invalid or duplicate `transaction_id` records. | M |
| FR2 | Score every valid transaction with an ML model and store `fraud_score`. | M |
| FR3 | Assign `approve`, `review`, or `block` from configurable score thresholds. | M |
| FR4 | Check the card blocklist before ML scoring; block a match with reason `card reported stolen`. | M |
| FR5 | Apply at least one velocity rule (more than N transactions per card in M minutes) and store its reason. | S |
| FR6 | Show a live transaction monitor with date, amount, decision, and card filters plus pagination. | M |
| FR7 | List `review` and `block` alerts; let analysts mark confirmed fraud or false positive. | M |
| FR8 | Let analysts report a card as stolen, lost, or compromised; view and resolve/remove reports. Handle cards by token only. | M |
| FR9 | Show all transactions, alerts, and status on a card history page. | S |
| FR10 | Show total transactions, fraud rate, alerts per hour, amount blocked, top risky merchant categories, and a time series. | M |
| FR11 | Explain flags with triggered rules or top model factors. | S |
| FR12 | Provide a threshold what-if slider for alert, missed-fraud, and false-alarm changes. | C |
| FR13 | Show held-out model precision, recall, and confusion matrix. | M |
| FR14 | Require JWT login with `analyst` and `admin` roles; only admins change thresholds and users. | M |
| FR15 | Provide a `Simulate transaction` demo action. | C |

## Nonfunctional requirements

- Validate at API and consumer boundaries; use parameterized SQL and safe
  errors. Keep secrets in `.env`.
- Never store or log real card numbers, CVV, expiry, or IBAN. Use HMAC card
  tokens only.
- Index `card_id`, `txn_time`, and `decision`. Measure blocklist lookup and a
  dashboard query before and after optimization; report the measurements.
- Make the consumer idempotent across restarts. Store failed records in a
  rejected table rather than losing them.
- Start the full stack with `docker compose up`; document versions and keep
  `training/`, `pipeline/`, `api/`, `frontend/`, and `db/` responsibilities clear.
- Keep test evidence with input, expected, and actual results for validation,
  blocklist, scoring, API endpoints, invalid inputs, and edge cases.

## Design decisions

1. Flow: `producer.py -> Kafka -> consumer.py (rules + ML) -> PostgreSQL <- FastAPI <- React`.
2. Train separately: `train_model.py` reads the dataset, splits it (time-based
   if possible), and saves `model.pkl` and `future_transactions.csv`.
3. Use Spark for batch preparation, training features, and aggregates; Kafka
   handles streaming.
4. Keep FastAPI mostly read-only, with alert review, card reports, and auth.
5. Store stolen-card reports in the project's `card_blocklist` table.
6. Apply certain rules first, then probabilistic ML scoring.
7. Poll for dashboard updates instead of using WebSockets.
8. Generate missing `card_id`, merchant, and country fields in the simulated
   bank producer and document the generation. The dataset labels remain hidden
   from the live scoring path.

## Out of scope

Real bank integration and card data, automatic retraining, Kubernetes, CI/CD
beyond a simple pipeline, and a mobile app.

## Planned endpoints

`POST /auth/login`, `GET /transactions`, `GET /transactions/{id}`,
`GET /alerts`, `PATCH /alerts/{id}`, `POST /cards/report`,
`GET /cards/blocklist`, `PATCH /cards/{card_id}`,
`GET /cards/{card_id}/history`, `GET /stats/summary`,
`GET /stats/timeseries`, `GET /model/performance`,
`GET/PUT /settings/thresholds` (admin), `GET /health`, and optional
`POST /simulate`.

## Open assumptions

- Dataset choice is the public ULB / OpenML 1597 dataset. It has no card,
  merchant, or country fields, and its time is seconds elapsed from the first
  transaction. The simulated producer must generate missing fields. Confirm
  whether time-based splitting is suitable for the chosen train/holdout setup.
- Group size and task split remain undefined.
