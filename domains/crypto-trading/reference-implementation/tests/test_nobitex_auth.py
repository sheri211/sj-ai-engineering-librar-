import base64
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from sj_trader.nobitex_auth import (
    NobitexAuthenticationError, decode_private_seed, sign_request,
)


class NobitexSigningTests(unittest.TestCase):
    def setUp(self):
        self.seed = bytes(range(32))
        self.private = base64.urlsafe_b64encode(self.seed).decode().rstrip("=")
        self.public = "test-public-key"

    def test_decodes_32_byte_seed(self):
        self.assertEqual(decode_private_seed(self.private), self.seed)

    def test_signs_exact_method_path_query_and_raw_body(self):
        headers = sign_request(
            self.public, self.private, "post",
            "/users/wallets/list?currency=btc",
            b'{"wallet":"spot"}', timestamp_seconds=1_800_000_000,
        )
        self.assertEqual(headers.key, self.public)
        self.assertEqual(headers.timestamp, "1800000000")
        signature = base64.urlsafe_b64decode(headers.signature + "==")
        private = Ed25519PrivateKey.from_private_bytes(self.seed)
        public = private.public_key()
        message = b"1800000000POST/users/wallets/list?currency=btc" + b'{"wallet":"spot"}'
        public.verify(signature, message)

    def test_rejects_non_32_byte_key(self):
        bad = base64.urlsafe_b64encode(b"short").decode()
        with self.assertRaises(NobitexAuthenticationError):
            decode_private_seed(bad)

    def test_rejects_path_without_leading_slash(self):
        with self.assertRaises(NobitexAuthenticationError):
            sign_request(self.public, self.private, "GET", "users/profile")

    def test_rejects_non_bytes_body(self):
        with self.assertRaises(NobitexAuthenticationError):
            sign_request(self.public, self.private, "POST", "/x", "{}")


if __name__ == "__main__":
    unittest.main()
