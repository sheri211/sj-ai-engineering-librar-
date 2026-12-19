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
    ("POST", "/market/orders/status"),
}

class NobitexAPIError(RuntimeError):
    pass

@dataclass(frozen=True)
class ReadOnlyAccountSnapshot:
    profile: dict
    wallets: tuple[dict, ...]
    orders: tuple[dict, ...]
    open_orders: tuple[dict, ...]
    recent_trades: tuple[dict, ...]
    observed_at_ms: int

class NobitexReadOnlyClient:
    """Private API adapter restricted to four GET routes. Cannot place/cancel orders."""
    def __init__(self, public_key: str, private_key: str, *, timeout: float = 12.0,
                 transport=None, base_url: str = BASE_URL,
                 pagination_interval_seconds: float = 2.05):
        if not (1 <= timeout <= 30):
            raise ValueError("timeout must be between 1 and 30 seconds")
        if not 0 <= pagination_interval_seconds <= 60:
            raise ValueError("pagination interval must be between 0 and 60 seconds")
        if base_url != BASE_URL:
            raise ValueError("production endpoint is fixed; custom hosts are disabled")
        self.public_key, self.private_key = public_key, private_key
        self.timeout, self.transport = timeout, transport or self._transport
        self.pagination_interval_seconds = pagination_interval_seconds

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

    def _post_read(self, path: str, body: dict) -> dict:
        if ("POST", path) not in _ALLOWED:
            raise NobitexAPIError("endpoint is not in the read-only allow-list")
        if not isinstance(body, dict):
            raise NobitexAPIError("read-only POST body must be an object")
        raw_body = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        headers = sign_request(
            self.public_key, self.private_key, "POST", path, raw_body
        ).as_dict()
        headers["Accept"] = "application/json"
        headers["Content-Type"] = "application/json"
        headers["User-Agent"] = "SJTrader/0.1 read-only"
        req = Request(BASE_URL + path, data=raw_body, headers=headers, method="POST")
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

    def order_status(
        self, *, order_id: int | None = None, client_order_id: str | None = None
    ) -> dict:
        """Read a single BTCIRT Spot order; this POST endpoint does not mutate state."""
        if order_id is None and client_order_id is None:
            raise ValueError("order_id or client_order_id is required")
        if order_id is not None and (
            isinstance(order_id, bool) or not isinstance(order_id, int) or order_id <= 0
        ):
            raise ValueError("order_id must be a positive integer")
        if client_order_id is not None and (
            not isinstance(client_order_id, str) or not client_order_id.strip()
            or len(client_order_id) > 128
        ):
            raise ValueError("client_order_id must be a non-empty string of at most 128 characters")
        body = {}
        if order_id is not None:
            body["id"] = order_id
        if client_order_id is not None:
            body["clientOrderId"] = client_order_id
        data = self._post_read("/market/orders/status", body)
        row = data.get("order")
        if not isinstance(row, dict):
            raise NobitexAPIError("order status response has unexpected shape")
        if not self._spot_btcirt([row]):
            raise NobitexAPIError("returned order is not a BTCIRT Spot order")
        return row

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

    @staticmethod
    def _spot_btcirt(rows: list[dict]) -> tuple[dict, ...]:
        return tuple(x for x in rows
                     if str(x.get("srcCurrency", "")).casefold() in {"btc", "bitcoin"}
                     and str(x.get("dstCurrency", "")).casefold() in {"rls", "﷼", "rial"}
                     and str(x.get("tradeType", "Spot")).casefold() == "spot")

    def _paged_records(self, path: str, *, record_key: str, params: dict,
                       page_size: int, max_pages: int) -> tuple[dict, ...]:
        if not 1 <= page_size <= 1000 or not 1 <= max_pages <= 1000:
            raise ValueError("pagination bounds are invalid")
        collected: dict[str, dict] = {}
        trade_cursor = 1
        last_request_monotonic = None
        for page in range(1, max_pages + 1):
            if last_request_monotonic is not None:
                wait = self.pagination_interval_seconds - (time.monotonic() - last_request_monotonic)
                if wait > 0:
                    time.sleep(wait)
            last_request_monotonic = time.monotonic()
            query = dict(params)
            query["pageSize"] = page_size
            if path == "/market/orders/list":
                # Nobitex explicitly forbids using page and fromId together.
                query["page"] = page
            elif path == "/market/trades/list":
                query["fromId"] = trade_cursor
            data = self._get(path, query)
            rows = data.get(record_key)
            if not isinstance(rows, list) or any(not isinstance(x, dict) for x in rows):
                raise NobitexAPIError(record_key + " response has unexpected shape")
            for row in rows:
                identity = row.get("id")
                if identity is None:
                    raise NobitexAPIError(record_key + " row is missing stable id")
                key = str(identity)
                prior = collected.get(key)
                if prior is not None and prior != row:
                    raise NobitexAPIError(record_key + " pagination returned conflicting duplicate id")
                collected[key] = row
            if not rows:
                break
            if path == "/market/trades/list":
                ids = [row.get("id") for row in rows]
                if any(isinstance(x, bool) or not str(x).isdigit() for x in ids):
                    raise NobitexAPIError("trade pagination requires integer IDs")
                numeric_ids = [int(x) for x in ids]
                if numeric_ids != sorted(numeric_ids):
                    raise NobitexAPIError("trade page is not ascending; refusing unsafe fromId continuation")
                next_cursor = max(numeric_ids) + 1
                if next_cursor <= trade_cursor:
                    raise NobitexAPIError("trade pagination cursor did not advance")
                trade_cursor = next_cursor
                has_next = data.get("hasNext")
                if has_next is False or (has_next is None and len(rows) < page_size):
                    break
            elif len(rows) < page_size:
                break
        else:
            raise NobitexAPIError(record_key + " pagination exceeded max_pages safety bound")
        return tuple(collected[k] for k in sorted(collected, key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x)))

    def order_history(self, *, status: str = "all", page_size: int = 1000,
                      max_pages: int = 100) -> tuple[dict, ...]:
        if status not in {"all", "open", "done", "close"}:
            raise ValueError("status must be all/open/done/close")
        rows = self._paged_records("/market/orders/list", record_key="orders",
            params={"srcCurrency": "btc", "dstCurrency": "rls", "details": "2",
                    "status": status}, page_size=page_size, max_pages=max_pages)
        return self._spot_btcirt(list(rows))

    def trade_history(self, *, page_size: int = 100, max_pages: int = 100) -> tuple[dict, ...]:
        rows = self._paged_records("/market/trades/list", record_key="trades",
            params={"srcCurrency": "btc", "dstCurrency": "rls", "myTradesOnly": "yes"},
            page_size=page_size, max_pages=max_pages)
        return tuple(x for x in rows
                     if str(x.get("srcCurrency", "")).casefold() in {"btc", "bitcoin"}
                     and str(x.get("dstCurrency", "")).casefold() in {"rls", "﷼", "rial"})

    def open_orders(self) -> tuple[dict, ...]:
        return self.order_history(status="open")

    def recent_trades(self) -> tuple[dict, ...]:
        return self.trade_history()

    def account_snapshot(self) -> ReadOnlyAccountSnapshot:
        # Each operation is independently read-only. Partial failures fail the whole snapshot.
        profile = self.profile()
        wallets = self.wallets()
        orders = self.order_history(status="all")
        open_orders = tuple(x for x in orders if str(x.get("status", "")).casefold() in {"new", "active", "inactive", "partiallydone"})
        trades = self.recent_trades()
        return ReadOnlyAccountSnapshot(profile, wallets, orders, open_orders, trades, int(time.time()*1000))
