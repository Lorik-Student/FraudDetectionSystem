import unittest
from datetime import UTC, datetime

from fastapi import HTTPException
from frauddetectionsystem.repositories.transactions import (
    get_transaction_timeseries,
    list_transactions,
)
from frauddetectionsystem.routers.transactions_router import read_transactions


class FakeResult:
    def __init__(self, rows=(), total=3):
        self.rows = rows
        self.total = total

    def mappings(self):
        return self

    def one(self):
        return {"total": self.total}

    def __iter__(self):
        return iter(self.rows)


class FakeSession:
    def __init__(self):
        self.calls = []

    async def execute(self, statement, parameters):
        self.calls.append((str(statement), parameters))
        return FakeResult()


class TransactionListQueryTests(unittest.IsolatedAsyncioTestCase):
    async def test_unfiltered_listing_uses_bound_pagination_and_returns_total(self) -> None:
        session = FakeSession()

        page = await list_transactions(session, limit=20, offset=40, actual_is_fraud=None)

        self.assertNotIn("WHERE", session.calls[0][0])
        self.assertEqual(session.calls[0][1], {})
        self.assertEqual(session.calls[1][1], {"limit": 20, "offset": 40})
        self.assertEqual(page, {"items": [], "total": 3, "limit": 20, "offset": 40})

    async def test_filters_are_static_and_values_are_bound(self) -> None:
        session = FakeSession()
        start_time = datetime(2026, 12, 1, tzinfo=UTC)
        end_time = datetime(2026, 12, 2, tzinfo=UTC)

        await list_transactions(
            session,
            limit=10,
            offset=0,
            actual_is_fraud=True,
            min_amount=5.5,
            max_amount=50,
            start_time=start_time,
            end_time=end_time,
        )

        query = session.calls[0][0]
        parameters = session.calls[0][1]
        self.assertIn("actual_is_fraud IS TRUE", query)
        self.assertIn("amount >= :min_amount", query)
        self.assertIn("amount <= :max_amount", query)
        self.assertIn("transaction_time >= :start_time", query)
        self.assertIn("transaction_time <= :end_time", query)
        self.assertEqual(
            parameters,
            {
                "min_amount": 5.5,
                "max_amount": 50,
                "start_time": start_time,
                "end_time": end_time,
            },
        )

    async def test_timeseries_uses_a_bounded_hour_parameter(self) -> None:
        session = FakeSession()

        buckets = await get_transaction_timeseries(session, hours=24)

        self.assertEqual(buckets, [])
        self.assertIn("generate_series", session.calls[0][0])
        self.assertEqual(session.calls[0][1], {"hours": 24})

    async def test_invalid_filter_ranges_return_422_without_querying(self) -> None:
        session = FakeSession()

        with self.assertRaises(HTTPException) as raised:
            await read_transactions(
                session,
                {},
                min_amount=20,
                max_amount=10,
            )

        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(session.calls, [])


if __name__ == "__main__":
    unittest.main()
