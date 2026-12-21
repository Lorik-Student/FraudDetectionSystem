# FraudDetectionSystem

## Quick start

Install Docker Compose and [uv](https://docs.astral.sh/uv/). Python 3.13 is set
in `.python-version`.

Create your local environment file and replace the example database and
pgAdmin passwords. Set `POSTGRES_APP_PASSWORD` and `SECRET_KEY` to separate
random values of at least 32 characters; generate each with
`openssl rand -hex 32`.

```bash
cp .env.example .env
uv sync
docker compose up -d
```

Compose starts Kafka and PostgreSQL, applies Flyway migrations, then starts the
API and dashboard. Check services with `docker compose ps`.
Flyway uses the bootstrap `POSTGRES_USER`; the API and writer use the
least-privilege `fraud_app` account created by migration V7.

- Dashboard: <http://localhost:5173>
- API docs: <http://localhost:8000/docs>

On the dashboard, choose **New here? Create an analyst account** to register
and sign in.

New accounts are analysts. To enable the admin-only threshold settings for a
local account, register first, then run:

```bash
docker compose exec api uv run --no-sync python scripts/promote_admin.py <username>
```

Sign out and back in to refresh the role shown in the dashboard.
Admins can update score thresholds and manage analyst/admin roles from
**Settings**. At least one admin account must remain.

The dashboard has separate **Transactions**, **Alerts**, **Cards**, and
**Demo bank** views. Use Demo bank to send a payment through Kafka with a
pseudonymous demo card profile. The simulated payment has no ULB feature vector,
so it is shown as unscored. Dataset replay rows can be scored because they carry
the required anonymized V1–V28 values. Card reports are checked by the consumer
before it scores a transaction.

To load the public dataset, see [the dataset steps](data/DATASET.md). In
short, download and publish it with:

```bash
uv run python -m frauddetectionsystem.dataset_download
uv run python -m frauddetectionsystem.dataset_producer data/raw/creditcard.csv
```

## Use the application

Register an analyst and get a bearer token:

```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"analyst","email":"analyst@example.com","password":"a-long-demo-password"}'

curl -X POST http://localhost:8000/auth/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'username=analyst&password=a-long-demo-password'
```

Submit a transaction with the returned `access_token`:

```bash
curl -X POST http://localhost:8000/transactions \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <access_token>' \
  -d '{"account_id":"account-1","amount":12.50,"merchant":"shop"}'
```

The runnable pipeline validates Kafka events, sends invalid records to a
reject topic, and stores valid transactions in PostgreSQL. Replaying a dataset
row does not create duplicates.

The validator applies the trained, class-balanced Logistic Regression model
to dataset events. Historical labels are stored as `actual_is_fraud`; model
results are stored separately as `is_fraud`. Analyst submissions can be scored
when they include the dataset's complete V1–V28 feature map. Submissions with
only account, merchant, and amount remain unclassified because the public
dataset does not contain those identifiers.

Demo card tokens are HMAC-derived from server-side profile labels using
`CARD_TOKEN_SECRET` or the configured `SECRET_KEY`. The UI never requests or
stores payment card details.

Training, threshold selection, held-out metrics, and model limits are recorded
in [docs/model-evaluation.md](docs/model-evaluation.md). To retrain after
updating the downloaded dataset, run:

```bash
uv run python -m frauddetectionsystem.train_model
```

Then rebuild and restart the validator with `docker compose up -d --build
transaction-consumer`.

Transaction reads and analytics require JWT bearer auth. The API provides
`GET /transactions` with source-label, amount, and time filters plus
total-aware pagination; `GET /transactions/{event_id}` for details;
`GET /stats/summary`, `GET /stats/timeseries`, and
`GET /model/performance` for dashboard and held-out model results.
Dataset source details, preparation and limitations are in
[data/DATASET.md](data/DATASET.md).

Automated and Compose smoke check results are recorded in
[docs/testing.md](docs/testing.md). Performance evidence and measurement
limits are in [docs/performance.md](docs/performance.md). Testable feature
requirements are listed in [docs/requirements.md](docs/requirements.md). The
problem analysis, system architecture, data model, and design limits are in
[docs/system-design.md](docs/system-design.md).
The approved business scope and planned endpoints are in
[docs/business-technical-requirements.md](docs/business-technical-requirements.md).

## 21st.dev UI tooling

Install the CLI globally and sign in once for interactive use:

```bash
npm i -g @21st-dev/cli
21st login
```

Use the catalog and local design checks with `21st find "dashboard"` and
`21st check frontend/src/`. In CI or scripts, store the key as the
`API_KEY_21ST` secret and pass it to authenticated commands with
`--api-key "$API_KEY_21ST"`; the CLI also reads the `API_KEY_21ST` environment
variable directly. Never commit the key.

## Development

Add packages with `uv add <package>` or `uv add --dev <package>` and commit
`uv.lock`. Flyway migrations live in `db/migrations` and run during
`docker compose up`; they are the source of truth for PostgreSQL structure.
Pydantic models in the backend's `schemas/` validate API and Kafka payloads.
After adding a migration, apply it with
`docker compose run --rm flyway`.

Reset the local database:

```bash
docker compose down -v
docker compose up -d
```

Warning: `down -v` deletes database data.
