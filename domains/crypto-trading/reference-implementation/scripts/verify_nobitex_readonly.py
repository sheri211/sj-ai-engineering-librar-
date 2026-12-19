"""Operator-run, read-only validation of Nobitex API-key authentication.

Loads secrets only from Windows Credential Manager and calls only the client's
four GET allow-listed endpoints. It never submits, cancels, transfers, or withdraws.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from sj_trader.windows_credentials import load_api_key, CredentialStoreError
from sj_trader.nobitex_private import NobitexReadOnlyClient, NobitexAPIError
from sj_trader.account_ledger import LocalAccountLedger
from sj_trader.account_sync import reconcile_account_snapshot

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
    roaming = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    app_data = roaming / "SJ" / "SJTrader"
    ledger_path = app_data / "local-account-ledger.sqlite3"
    if ledger_path.exists():
        ledger = LocalAccountLedger(ledger_path)
        try:
            if ledger.has_opening_balances:
                independent = reconcile_account_snapshot(
                    snapshot, local_balances=ledger.balances(),
                    local_orders=ledger.orders(), local_trades=ledger.trades())
                fee_audit = ledger.fee_reconciliation_status()
                report["independent_reconciliation"] = {
                    "consistent": independent.consistent,
                    "checked_balances": independent.checked_balances,
                    "checked_orders": independent.checked_orders,
                    "checked_trades": independent.checked_trades,
                    "difference_count": len(independent.differences),
                    "fee_audit_complete": fee_audit["complete"],
                    "fee_fills_checked": fee_audit["checked_fills"],
                    "fee_fills_total": fee_audit["total_fills"],
                    "fee_fills_unresolved": fee_audit["unresolved_fills"],
                    "exchange_fee_currency_independently_verified": False,
                    "history_completeness_independently_verified": False,
                }
            else:
                report["independent_reconciliation"] = {
                    "available": False, "reason": "local_opening_balance_baseline_missing"}
        finally:
            ledger.close()
    else:
        report["independent_reconciliation"] = {
            "available": False, "reason": "local_account_ledger_not_found"}
    text=json.dumps(report,ensure_ascii=False,indent=2)
    if a.output:
        output=Path(a.output).expanduser(); output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(text+"\n",encoding="utf-8")
    print(text)
    return 0
if __name__=="__main__": raise SystemExit(main())
