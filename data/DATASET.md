# Dataset

## Credit Card Fraud Detection (ULB / Worldline)

- Source: [OpenML dataset 1597](https://www.openml.org/search?id=1597&type=data) (ULB / Worldline); [Kaggle source page](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud)
- Format: `creditcard.csv`, with `Time`, `V1`–`V28`, `Amount`, and `Class` columns.
- Reported volume: 284,807 rows, including 492 fraud labels. The ingest command reports the actual rows it reads.
- Labels: `Class=1` is fraud; `Class=0` is legitimate. They are stored as `actual_is_fraud`, separate from the system's future prediction field.
- Source check: the downloaded copy contains 284,807 rows, 492 fraud labels, and 1,825 zero-amount rows. Zero amounts are valid source data; the manual API still requires a positive amount.
- Limitations: time is seconds elapsed from the dataset's first transaction; card and merchant identifiers are not included. `V1`–`V28` are anonymized features. Amount currency is unspecified.

## Preparation and ingest

1. Run `uv run python -m frauddetectionsystem.dataset_download`. This downloads OpenML's public ARFF and converts it to `data/raw/creditcard.csv`; the raw files are ignored by Git. Alternatively, download `creditcard.csv` from Kaggle and place it there.
2. Start the stack with `docker compose up -d`.
3. From the project root, run `uv run python -m frauddetectionsystem.dataset_producer data/raw/creditcard.csv`.

The producer checks the exact CSV header, converts each source row to a Kafka event without inventing account or merchant values, and uses a stable event ID based on row position. Bad rows are sent to the normal validation and rejection path.
