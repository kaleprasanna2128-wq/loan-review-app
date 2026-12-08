import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from api.auth import AuthenticationError, verify_id_token


TENANT_ID = "11111111-2222-4333-8444-555555555555"
CLIENT_ID = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"


class TokenVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public_key = cls.private_key.public_key()

    def make_token(self, **overrides):
        now = int(time.time())
        claims = {
            "iss": f"https://login.microsoftonline.com/{TENANT_ID}/v2.0",
            "aud": CLIENT_ID,
            "tid": TENANT_ID,
            "iat": now,
            "exp": now + 3600,
            "sub": "test-subject",
        }
        claims.update(overrides)
        return jwt.encode(claims, self.private_key, algorithm="RS256")

    def verify(self, token):
        client = SimpleNamespace(
            get_signing_key_from_jwt=lambda _: SimpleNamespace(key=self.public_key)
        )
        with (
            patch.dict(
                os.environ,
                {
                    "MICROSOFT_TENANT_ID": TENANT_ID,
                    "MICROSOFT_CLIENT_ID": CLIENT_ID,
                },
            ),
            patch("api.auth._get_jwks_client", return_value=client),
        ):
            return verify_id_token(f"Bearer {token}")

    def test_accepts_valid_token_from_configured_tenant(self):
        claims = self.verify(self.make_token())

        self.assertEqual(claims["tid"], TENANT_ID)

    def test_rejects_token_from_another_tenant(self):
        token = self.make_token(tid="99999999-2222-4333-8444-555555555555")

        with self.assertRaises(AuthenticationError):
            self.verify(token)

    def test_rejects_token_for_another_application(self):
        token = self.make_token(aud="bbbbbbbb-cccc-4ddd-8eee-ffffffffffff")

        with self.assertRaises(AuthenticationError):
            self.verify(token)

    def test_rejects_missing_bearer_token(self):
        with patch.dict(
            os.environ,
            {
                "MICROSOFT_TENANT_ID": TENANT_ID,
                "MICROSOFT_CLIENT_ID": CLIENT_ID,
            },
        ):
            with self.assertRaises(AuthenticationError):
                verify_id_token(None)
