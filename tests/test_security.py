import os
import unittest
from unittest.mock import patch
from uuid import UUID

import jwt
from frauddetectionsystem.security import (
    ALGORITHM,
    create_access_token,
    hash_password,
    verify_password,
)


class SecurityTests(unittest.TestCase):
    def test_password_hash_verifies_without_storing_plaintext(self) -> None:
        password = "a-long-test-password"
        password_hash = hash_password(password)

        self.assertNotEqual(password_hash, password)
        self.assertTrue(verify_password(password, password_hash))
        self.assertFalse(verify_password("wrong-password", password_hash))

    def test_access_token_contains_user_id_and_expiry(self) -> None:
        user_id = UUID("2edee211-8f19-4e16-bc7b-30a8ca6107c9")
        with patch.dict(os.environ, {"SECRET_KEY": "test-secret-key-at-least-32-characters"}):
            token = create_access_token(user_id)
            payload = jwt.decode(
                token,
                "test-secret-key-at-least-32-characters",
                algorithms=[ALGORITHM],
            )

        self.assertEqual(payload["sub"], str(user_id))
        self.assertIn("exp", payload)


if __name__ == "__main__":
    unittest.main()
