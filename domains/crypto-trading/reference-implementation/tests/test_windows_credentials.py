import unittest
from unittest.mock import patch
from sj_trader.windows_credentials import CredentialStoreError, load_api_key, save_api_key


class CredentialStoreTests(unittest.TestCase):
    @patch("sj_trader.windows_credentials.sys.platform", "linux")
    def test_non_windows_platform_fails_closed(self):
        with self.assertRaises(CredentialStoreError):
            save_api_key("public", "private")
        with self.assertRaises(CredentialStoreError):
            load_api_key()


if __name__ == "__main__":
    unittest.main()
