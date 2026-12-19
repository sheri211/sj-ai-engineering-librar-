"""Operator-run, read-only validation of Nobitex API-key authentication.

Loads secrets only from Windows Credential Manager and calls only the client's
four GET allow-listed endpoints. It never submits, cancels, transfers, or withdraws.
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from sj_trader.windows_credentials import load_api_key, CredentialStoreError
from sj_trader.nobitex_private import NobitexReadOnlyClient, NobitexAPIError

def main(argv=None):
    p=argparse.ArgumentParser(description="Read-only Nobitex API-key connectivity check")
    p.add_argument("--confirm-read-only",action="store_true",required=True,
        help="Acknowledge that profile, wallet, order and recent trade data will be read")
    p.add_argument("--output",default=None,help="Optional redacted JSON report path")
    a=p.parse_args(argv)
    try:
        credentials=load_api_key()
        if credentials is None:
            print("No Nobitex API key is stored in Windows Credential Manager.",file=sys.stderr)
            return 2
        public_key,private_key=credentials
        snapshot=NobitexReadOnlyClient(public_key,private_key,timeout=12).account_snapshot()
    except (CredentialStoreError,NobitexAPIError) as exc:
        # Never echo exception text or credential material into a terminal/log.
        print("Read-only verification failed: "+type(exc).__name__,file=sys.stderr)
        return 3
    report={
        "venue":"nobitex","symbol_scope":"BTCIRT spot",
        "observed_at_ms":snapshot.observed_at_ms,
        "profile_read":isinstance(snapshot.profile,dict),
        "wallet_records":len(snapshot.wallets),
        "order_records":len(snapshot.orders),
        "open_order_records":len(snapshot.open_orders),
        "recent_trade_records":len(snapshot.recent_trades),
        "http_methods_used":["GET"],
        "mutating_endpoints_available":False,
        "credential_material_logged":False,
        "account_data_values_redacted":True,
        "live_order_execution_tested":False,
    }
    text=json.dumps(report,ensure_ascii=False,indent=2)
    if a.output: Path(a.output).expanduser().write_text(text+"\n",encoding="utf-8")
    print(text)
    return 0
if __name__=="__main__": raise SystemExit(main())
