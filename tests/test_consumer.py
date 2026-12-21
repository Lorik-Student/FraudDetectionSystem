import asyncio
import csv
import json
import tempfile
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from frauddetectionsystem.consumer import REJECT_TOPIC, VALID_TOPIC, validate_record
from frauddetectionsystem.dataset_download import convert_arff
from frauddetectionsystem.dataset_producer import (
    FEATURE_COLUMNS,
    publish_dataset,
    to_event,
)
from frauddetectionsystem.schemas.transactions_schema import TransactionEvent
from frauddetectionsystem.storage import flush_batch, store_transaction


class ValidateRecordTests(unittest.TestCase):
    def test_valid_event_routes_to_validated_topic(self) -> None:
        raw = json.dumps(
            {
                "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
                "account_id": "acct-1",
                "amount": 12.5,
                "merchant": "shop",
                "timestamp": "2026-01-01T00:00:00Z",
            }
        ).encode()

        topic, value = validate_record(raw)

        self.assertEqual(topic, VALID_TOPIC)
        event = json.loads(value)
        self.assertEqual(event["account_id"], "acct-1")
        self.assertEqual(event["amount"], 12.5)
        self.assertIsNone(event["is_fraud"])

    def test_classifier_prediction_is_separate_from_source_label(self) -> None:
        class FakeDetector:
            def predict(self, amount, features):
                self.amount = amount
                self.features = features
                return True

        detector = FakeDetector()
        event = {
            "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
            "amount": 12.5,
            "relative_time_seconds": 20,
            "features": {name: 0.1 for name in FEATURE_COLUMNS},
            "actual_is_fraud": False,
        }

        topic, value = validate_record(json.dumps(event).encode(), detector)

        self.assertEqual(topic, VALID_TOPIC)
        result = json.loads(value)
        self.assertFalse(result["actual_is_fraud"])
        self.assertTrue(result["is_fraud"])
        self.assertEqual(detector.amount, 12.5)
        self.assertEqual(len(detector.features), 28)

    def test_reported_card_is_blocked_before_scoring(self) -> None:
        class FakeDetector:
            called = False

            def score(self, amount, features):
                self.called = True
                return 0.1

        detector = FakeDetector()
        card_id = "card_" + "a" * 64
        event = {
            "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
            "card_id": card_id,
            "amount": 12.5,
            "relative_time_seconds": 20,
            "features": {name: 0.1 for name in FEATURE_COLUMNS},
        }

        topic, value = validate_record(
            json.dumps(event).encode(), detector, {card_id: "stolen"}
        )

        result = json.loads(value)
        self.assertEqual(topic, VALID_TOPIC)
        self.assertEqual(result["decision"], "block")
        self.assertEqual(result["decision_reason"], "card reported stolen")
        self.assertFalse(detector.called)

    def test_configured_thresholds_drive_operational_decision(self) -> None:
        class FakeDetector:
            threshold = 0.9

            def score(self, amount, features):
                return 0.8

        event = {
            "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
            "amount": 12.5,
            "relative_time_seconds": 20,
            "features": {name: 0.1 for name in FEATURE_COLUMNS},
        }
        topic, value = validate_record(
            json.dumps(event).encode(), FakeDetector(), thresholds=(0.5, 0.95)
        )

        result = json.loads(value)
        self.assertEqual(topic, VALID_TOPIC)
        self.assertFalse(result["is_fraud"])
        self.assertEqual(result["decision"], "review")

    def test_incomplete_feature_vector_is_rejected(self) -> None:
        event = {
            "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
            "amount": 12.5,
            "relative_time_seconds": 20,
            "features": {"V1": 0.1},
            "actual_is_fraud": False,
        }

        topic, value = validate_record(json.dumps(event).encode())

        self.assertEqual(topic, REJECT_TOPIC)
        self.assertTrue(json.loads(value)["errors"])

    def test_invalid_json_routes_to_reject_topic(self) -> None:
        topic, value = validate_record(b"not-json")

        self.assertEqual(topic, REJECT_TOPIC)
        rejected = json.loads(value)
        self.assertEqual(rejected["errors"][0]["type"], "invalid_json")
        self.assertNotIn("raw", rejected)

    def test_incomplete_event_routes_to_reject_topic(self) -> None:
        topic, value = validate_record(
            b'{"account_id":"private-account-123","amount":-99}'
        )

        self.assertEqual(topic, REJECT_TOPIC)
        rejected = json.loads(value)
        self.assertTrue(rejected["errors"])
        self.assertNotIn("raw", rejected)
        self.assertNotIn("private-account-123", value.decode())
        self.assertNotIn("-99", value.decode())

    def test_extra_fields_are_rejected(self) -> None:
        raw = (
            b'{"event_id":"2edee211-8f19-4e16-bc7b-30a8ca6107c9",'
            b'"account_id":"acct-1","amount":12.5,"merchant":"shop",'
            b'"unexpected":"value"}'
        )

        topic, _ = validate_record(raw)

        self.assertEqual(topic, REJECT_TOPIC)


class StoreTransactionTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_uses_bound_parameters_and_reports_duplicate(self) -> None:
        class FakeResult:
            rowcount = 0

        class FakeSession:
            statement = None
            parameters = None

            async def execute(self, statement, parameters):
                self.statement = statement
                self.parameters = parameters
                return FakeResult()

        session = FakeSession()
        event = TransactionEvent.model_validate(
            {
                "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
                "submitted_by_user_id": "81e61f42-62da-4a2d-b445-f70ce750c695",
                "account_id": "acct-1",
                "amount": 12.5,
                "merchant": "shop",
                "timestamp": "2026-01-01T00:00:00Z",
                "is_fraud": True,
            }
        )

        inserted = await store_transaction(session, event)

        self.assertFalse(inserted)
        self.assertIn("ON CONFLICT (event_id) DO UPDATE", str(session.statement))
        self.assertIn("transactions.is_fraud IS DISTINCT FROM EXCLUDED.is_fraud", str(session.statement))
        self.assertEqual(session.parameters[0]["account_id"], "acct-1")
        self.assertEqual(
            str(session.parameters[0]["submitted_by_user_id"]),
            "81e61f42-62da-4a2d-b445-f70ce750c695",
        )
        self.assertTrue(session.parameters[0]["is_fraud"])


class UnknownSubmitterTests(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_submitter_is_rejected_without_stopping_the_writer(self) -> None:
        class FakeMappings:
            def __iter__(self):
                return iter(())

        class FakeResult:
            def mappings(self):
                return FakeMappings()

        class FakeSession:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_args):
                return None

            @asynccontextmanager
            async def begin(self):
                yield

            async def execute(self, *_args):
                return FakeResult()

        class FakeConsumer:
            committed = False

            async def commit(self):
                self.committed = True

        class FakeProducer:
            def __init__(self):
                self.messages = []

            async def send(self, topic, key, value):
                future = asyncio.get_running_loop().create_future()
                future.set_result(None)
                self.messages.append((topic, key, json.loads(value)))
                return future

        event = {
            "event_id": "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
            "submitted_by_user_id": "81e61f42-62da-4a2d-b445-f70ce750c695",
            "account_id": "acct-1",
            "amount": 12.5,
            "merchant": "shop",
            "timestamp": "2026-01-01T00:00:00Z",
        }
        batch = [
            SimpleNamespace(key=b"acct-1", value=json.dumps(event).encode())
        ]
        consumer = FakeConsumer()
        producer = FakeProducer()

        with patch(
            "frauddetectionsystem.storage.get_sessionmaker",
            return_value=lambda: FakeSession(),
        ):
            await flush_batch(consumer, producer, batch)

        self.assertTrue(consumer.committed)
        self.assertEqual(producer.messages[0][0], REJECT_TOPIC)
        self.assertEqual(
            producer.messages[0][2]["errors"][0]["type"], "unknown_reference"
        )
        self.assertNotIn("raw", producer.messages[0][2])
        self.assertEqual(batch, [])


class DatasetProducerTests(unittest.TestCase):
    def test_invalid_dataset_row_does_not_publish_raw_values(self) -> None:
        class FakeProducer:
            def __init__(self) -> None:
                self.messages = []

            async def start(self):
                return None

            async def send(self, _topic, key, value):
                self.messages.append((key, json.loads(value)))
                delivery = asyncio.get_running_loop().create_future()
                delivery.set_result(None)
                return delivery

            async def stop(self):
                return None

        producer = FakeProducer()
        invalid_row = {"Amount": "private-value"}
        with (
            patch(
                "frauddetectionsystem.dataset_producer.AIOKafkaProducer",
                return_value=producer,
            ),
            patch(
                "frauddetectionsystem.dataset_producer.read_rows",
                return_value=iter([(7, invalid_row)]),
            ),
        ):
            published, rejected = asyncio.run(publish_dataset(Path("unused.csv")))

        self.assertEqual((published, rejected), (0, 1))
        self.assertEqual(producer.messages[0][1]["dataset_row"], 7)
        self.assertNotIn("raw", producer.messages[0][1])
        self.assertNotIn("private-value", json.dumps(producer.messages[0][1]))

    def test_source_row_keeps_label_and_anonymized_features(self) -> None:
        row = {name: "0.5" for name in FEATURE_COLUMNS}
        row.update({"Time": "10", "Amount": "2.5", "Class": "1"})

        event = to_event(row, row_number=4)

        self.assertEqual(event["relative_time_seconds"], 10.0)
        self.assertTrue(event["actual_is_fraud"])
        self.assertEqual(len(event["features"]), 28)
        self.assertNotIn("account_id", event)
        self.assertNotIn("merchant", event)

    def test_arff_conversion_preserves_header_and_values(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "source.arff"
            destination = Path(temporary_directory) / "creditcard.csv"
            source.write_text(
                "@relation test\n"
                "@attribute Time real\n"
                "@attribute Amount numeric\n"
                "@attribute Class {0,1}\n"
                "@data\n"
                "0,12.5,'1'\n",
                encoding="utf-8",
            )

            count = convert_arff(source, destination)

            self.assertEqual(count, 1)
            with destination.open(newline="", encoding="utf-8") as converted:
                rows = list(csv.reader(converted))
            self.assertEqual(rows[0], ["Time", "Amount", "Class"])
            self.assertEqual(rows[1], ["0", "12.5", "1"])

    def test_dataset_event_accepts_zero_amount(self) -> None:
        row = {name: "0.5" for name in FEATURE_COLUMNS}
        row.update({"Time": "10", "Amount": "0", "Class": "1"})

        event = to_event(row, row_number=5)

        self.assertEqual(event["amount"], 0)
        self.assertTrue(event["actual_is_fraud"])


if __name__ == "__main__":
    unittest.main()
