"""Publish rows from the ULB credit card fraud CSV to Kafka."""

import argparse
import asyncio
import csv
import json
import math
import os
import uuid
from collections.abc import Iterator
from pathlib import Path

from aiokafka import AIOKafkaProducer

from .schemas.feature_schema import FEATURE_COLUMNS

TOPIC = "transactions"
DATASET_NAMESPACE = uuid.UUID("876fd452-5bbf-4f98-b88f-83e40a5c9d84")
EXPECTED_COLUMNS = ("Time", *FEATURE_COLUMNS, "Amount", "Class")


def to_event(row: dict[str, str], row_number: int) -> dict:
    """Convert one source row without inventing account or merchant values."""
    event_id = uuid.uuid5(DATASET_NAMESPACE, str(row_number))
    amount = float(row["Amount"])
    relative_time = float(row["Time"])
    label = int(row["Class"])
    features = {name: float(row[name]) for name in FEATURE_COLUMNS}
    numeric_values = [amount, relative_time, *features.values()]
    if not all(math.isfinite(value) for value in numeric_values):
        raise ValueError("dataset row contains non-finite numeric values")
    if label not in (0, 1):
        raise ValueError("Class must be 0 or 1")

    return {
        "event_id": str(event_id),
        "amount": amount,
        "relative_time_seconds": relative_time,
        "features": features,
        "actual_is_fraud": bool(label),
    }


def read_rows(csv_path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    with csv_path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != EXPECTED_COLUMNS:
            raise ValueError("CSV columns do not match the documented ULB dataset format")
        yield from enumerate(reader)


async def publish_dataset(csv_path: Path) -> tuple[int, int]:
    producer = AIOKafkaProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"),
        acks="all",
    )
    published = rejected = 0
    pending = []
    await producer.start()
    try:
        for row_number, row in read_rows(csv_path):
            try:
                value = to_event(row, row_number)
            except (KeyError, TypeError, ValueError, OverflowError):
                value = {
                    "dataset_row": row_number,
                    "errors": [{"type": "invalid_dataset_row"}],
                }
                rejected += 1
            else:
                published += 1
            delivery = await producer.send(
                TOPIC,
                key=str(row_number).encode("ascii"),
                value=json.dumps(value).encode("utf-8"),
            )
            pending.append(delivery)
            if len(pending) >= 500:
                await asyncio.gather(*pending)
                pending.clear()
        if pending:
            await asyncio.gather(*pending)
    finally:
        await producer.stop()
    return published, rejected


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    arguments = parser.parse_args()
    published, rejected = await publish_dataset(arguments.csv_path)
    print(f"Published {published} valid rows; sent {rejected} invalid rows for rejection.")


if __name__ == "__main__":
    asyncio.run(main())
