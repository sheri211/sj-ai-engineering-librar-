"""Executable entry point used by Windows packaging tools."""
from sj_trader.desktop_app import main

if __name__ == "__main__":
    raise SystemExit(main())
