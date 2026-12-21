# Performance evidence

## First transaction-list page

- Measured: 2026-12-17 with PostgreSQL 16.16 and 284,810 rows in the isolated database (284,807 dataset rows plus three API demo rows).
- Operation: `EXPLAIN (ANALYZE, BUFFERS)` for the first 50 ordered transaction IDs and event IDs, with and without `actual_is_fraud IS TRUE`.
- Before V5: 1,253.694 ms without a label filter; 556.413 ms for the fraud filter. Both plans scanned and sorted the table.
- After V5: 0.366 ms without a label filter using an index-only scan; 67.223 ms for the fraud filter using the partial fraud listing index.
- Limits: Single local measurements; disk cache, concurrent ingestion, and container load affect timings. These are not service-level or production throughput claims. The API returns additional transaction fields, so its response time may differ.

## Dataset row validation and event mapping

- Measured: 2026-12-17, Python 3.13, local downloaded OpenML 1597 CSV.
- Command: `uv run python scripts/measure_dataset_transform.py`
- Input: 284,807 source rows.
- Result: 284,807 valid, 0 rejected; 6.674 seconds (about 42,674 rows/second).
- Scope: local CSV read, numeric validation, deterministic event ID, and feature mapping only. Excludes Kafka, database writes, and container startup. Treat the rate as a machine-specific baseline, not a production throughput claim.
