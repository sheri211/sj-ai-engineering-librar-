"""Allow-listed, read-only Nobitex API-key client. No order mutation endpoints exist here."""
from __future__ import annotations
import base64, json, time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .nobitex_auth import sign_request, NobitexAuthenticationError

BASE_URL = "https://apiv2.nobitex.ir"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024

class _RejectRedirects(HTTPRedirectHandler):
    """Never forward signed API requests or credentials to a redirect target."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
_ALLOWED = {
    ("GET", "/users/profile"),
    ("GET", "/users/wallets/list"),
    ("GET", "/market/orders/list"),
    ("GET", "/market/trades/list"),
}

class NobitexAPIError(RuntimeError):
    pass

@dataclass(frozen=True)
class ReadOnlyAccountSnapshot:
    profile: dict
    wallets: tuple[dict, ...]
    open_orders: tuple[dict, ...]
    recent_trades: tuple[dict, ...]
    observed_at_ms: int

class NobitexReadOnlyClient:
    """Private API adapter restricted to four GET routes. Cannot place/cancel orders."""
    def __init__(self, public_key: str, private_key: str, *, timeout: float = 12.0,
                 transport=None, base_url: str = BASE_URL):
        if not (1 <= timeout <= 30):
            raise ValueError("timeout must be between 1 and 30 seconds")
        if base_url != BASE_URL:
            raise ValueError("production endpoint is fixed; custom hosts are disabled")
        self.public_key, self.private_key = public_key, private_key
        self.timeout, self.transport = timeout, transport or self._transport

    @staticmethod
    def _transport(request: Request, timeout: float):
        # Redirects are rejected: a signed request must never be replayed to another host.
        opener = build_opener(_RejectRedirects())
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise NobitexAPIError("Nobitex response exceeded the 2 MiB safety limit")
            return response.status, raw

    def _get(self, path: str, params: dict | None = None) -> dict:
        if ("GET", path) not in _ALLOWED:
            raise NobitexAPIError("endpoint is not in the read-only allow-list")
        query = urlencode(params or {})
        full_path = path + (("?" + query) if query else "")
        headers = sign_request(self.public_key, self.private_key, "GET", full_path, b"").as_dict()
        headers["Accept"] = "application/json"
        headers["User-Agent"] = "SJTrader/0.1 read-only"
        req = Request(BASE_URL + full_path, headers=headers, method="GET")
        try:
            status, raw = self.transport(req, self.timeout)
        except HTTPError as exc:
            raise NobitexAPIError(f"Nobitex HTTP error {exc.code}") from None
        except (URLError, TimeoutError, OSError) as exc:
            raise NobitexAPIError(f"Nobitex network error: {type(exc).__name__}") from None
        if status != 200:
            raise NobitexAPIError(f"Nobitex returned HTTP {status}")
        if not isinstance(raw, (bytes, bytearray)):
            raise NobitexAPIError("Nobitex transport returned a non-byte response")
        if len(raw) > MAX_RESPONSE_BYTES:
            raise NobitexAPIError("Nobitex response exceeded the 2 MiB safety limit")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise NobitexAPIError("Nobitex returned invalid JSON") from None
        if not isinstance(payload, dict) or payload.get("status") not in {"ok", "success"}:
            code = payload.get("code", "unknown") if isinstance(payload, dict) else "invalid_response"
            raise NobitexAPIError(f"Nobitex API rejected read request: {code}")
        return payload

    def profile(self) -> dict:
        data = self._get("/users/profile")
        value = data.get("profile")
        if not isinstance(value, dict):
            raise NobitexAPIError("profile response has unexpected shape")
        return value

    def wallets(self) -> tuple[dict, ...]:
        data = self._get("/users/wallets/list")
        value = data.get("wallets")
        if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
            raise NobitexAPIError("wallet response has unexpected shape")
        return tuple(value)

    def open_orders(self) -> tuple[dict, ...]:
        data = self._get("/market/orders/list", {
            "srcCurrency": "btc", "dstCurrency": "rls", "details": "2", "status": "open"
        })
        value = data.get("orders")
        if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
            raise NobitexAPIError("orders response has unexpected shape")
        # Hard-filter to BTC/IRT spot; no margin/other market records enter the engine.
        return tuple(x for x in value
                     if str(x.get("srcCurrency", "")).casefold() in {"btc", "bitcoin"}
                     and str(x.get("dstCurrency", "")).casefold() in {"rls", "﷼", "rial"}
                     and str(x.get("tradeType", "Spot")).casefold() == "spot")

    def recent_trades(self) -> tuple[dict, ...]:
        data = self._get("/market/trades/list", {
            "srcCurrency": "btc", "dstCurrency": "rls", "myTradesOnly": "yes"
        })
        value = data.get("trades")
        if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
            raise NobitexAPIError("trades response has unexpected shape")
        return tuple(x for x in value
                     if str(x.get("srcCurrency", "")).casefold() in {"btc", "bitcoin"}
                     and str(x.get("dstCurrency", "")).casefold() in {"rls", "﷼", "rial"})

    def account_snapshot(self) -> ReadOnlyAccountSnapshot:
        # Each operation is independently read-only. Partial failures fail the whole snapshot.
        profile = self.profile()
        wallets = self.wallets()
        orders = self.open_orders()
        trades = self.recent_trades()
        return ReadOnlyAccountSnapshot(profile, wallets, orders, trades, int(time.time()*1000))
