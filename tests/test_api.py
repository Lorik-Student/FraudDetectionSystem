import json
import unittest
from uuid import UUID

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from frauddetectionsystem import api
from frauddetectionsystem.routers.transactions_router import submit_transaction
from frauddetectionsystem.schemas.transactions_schema import RiskThresholds, Transaction
from frauddetectionsystem.services.model_performance import load_model_performance
from pydantic import ValidationError


class FakeProducer:
    def __init__(self) -> None:
        self.messages = []

    async def send_and_wait(self, topic, key, value) -> None:
        self.messages.append((topic, key, value))


class TransactionApiTests(unittest.IsolatedAsyncioTestCase):
    def test_model_performance_report_exposes_real_held_out_metrics(self) -> None:
        report = load_model_performance()

        self.assertEqual(report["source"], "OpenML 1597 (ULB / Worldline)")
        self.assertEqual(report["split"]["test_rows"], 56962)
        self.assertEqual(
            len(report["metrics"]["confusion_matrix_tn_fp_fn_tp"]), 4
        )

    def test_transaction_rejects_nonpositive_and_nonfinite_amounts(self) -> None:
        request = {"account_id": "acct-1", "merchant": "shop"}
        for amount in (0, -1, float("nan"), float("inf"), float("-inf")):
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                Transaction.model_validate({**request, "amount": amount})

    def test_transaction_rejects_blank_account_and_merchant(self) -> None:
        request = {"account_id": "acct-1", "amount": 12.5, "merchant": "shop"}
        for field in ("account_id", "merchant"):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                Transaction.model_validate({**request, field: "  "})

    def test_risk_thresholds_require_review_before_block(self) -> None:
        with self.assertRaises(ValidationError):
            RiskThresholds(review_threshold=0.9, block_threshold=0.5)

    async def test_valid_transaction_is_published(self) -> None:
        producer = FakeProducer()
        transaction = Transaction.model_validate(
            {"account_id": "acct-1", "amount": 12.5, "merchant": "shop"}
        )
        response = await submit_transaction(
            transaction,
            producer,
            current_user={"uuid": UUID("2edee211-8f19-4e16-bc7b-30a8ca6107c9")},
        )

        self.assertEqual(response["status"], "submitted")
        self.assertEqual(producer.messages[0][0], "transactions")
        self.assertEqual(
            producer.messages[0][2]["submitted_by_user_id"],
            "2edee211-8f19-4e16-bc7b-30a8ca6107c9",
        )

    async def test_invalid_input_error_does_not_echo_submitted_values(self) -> None:
        with self.assertRaises(ValidationError) as raised:
            Transaction.model_validate(
                {"account_id": "private-account", "amount": -5, "merchant": "shop"}
            )
        error = RequestValidationError(raised.exception.errors())
        request = Request({"type": "http", "method": "POST", "path": "/transactions"})

        response = await api.validation_error_handler(request, error)

        body = response.body.decode("utf-8")
        self.assertNotIn("private-account", body)
        self.assertNotIn("-5", body)
        self.assertEqual(json.loads(body)["detail"][0]["field"], "amount")


if __name__ == "__main__":
    unittest.main()
