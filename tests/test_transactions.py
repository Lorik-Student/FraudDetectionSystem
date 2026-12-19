import unittest

from frauddetectionsystem.repositories.transactions import list_transactions


class TransactionListQueryTests(unittest.IsolatedAsyncioTestCase):
    async def test_unfiltered_listing_uses_limit_and_offset_parameters(self) -> None:
        class FakeResult:
            def mappings(self):
                return self

            def __iter__(self):
                return iter(())

        class FakeSession:
            statement = None
            parameters = None

            async def execute(self, statement, parameters):
                self.statement = statement
                self.parameters = parameters
                return FakeResult()

        session = FakeSession()

        await list_transactions(session, limit=20, offset=40, actual_is_fraud=None)

        self.assertNotIn("WHERE actual_is_fraud", str(session.statement))
        self.assertEqual(session.parameters, {"limit": 20, "offset": 40})

    async def test_label_filter_uses_static_predicate_and_bound_pagination(self) -> None:
        class FakeResult:
            def mappings(self):
                return self

            def __iter__(self):
                return iter(())

        class FakeSession:
            statement = None
            parameters = None

            async def execute(self, statement, parameters):
                self.statement = statement
                self.parameters = parameters
                return FakeResult()

        session = FakeSession()

        await list_transactions(session, limit=10, offset=0, actual_is_fraud=True)

        self.assertIn("WHERE actual_is_fraud IS TRUE", str(session.statement))
        self.assertEqual(session.parameters, {"limit": 10, "offset": 0})


if __name__ == "__main__":
    unittest.main()
