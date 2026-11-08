#!/usr/bin/env python3
"""FYERS token check - verifies the token in ../.env WITHOUT ever printing it.

Loads C:/Users/satta/Downloads/koreanguy/.env read-only (same pattern as
live_server.py), calls GET /profile with the configured FYERS_TOKEN, and prints
ONLY: status, expiry-ish fields, and a verdict. The token value never appears
in stdout, logs, or receipts.

Usage:
  python tools/fyers_token_check.py

Exit codes: 0 = token OK; 2 = token expired/invalid; 3 = token missing.
"""
import os
import sys
from pathlib import Path

ENV_PATH = Path("C:/Users/satta/Downloads/koreanguy/.env")


def load_env(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main() -> int:
    env = load_env(ENV_PATH)
    token = env.get("FYERS_TOKEN", "")
    client = env.get("FYERS_CLIENT_ID", "")
    if not token:
        print("FYERS_TOKEN: MISSING in .env - add a line: FYERS_TOKEN=<your token>")
        return 3
    print(f"FYERS_TOKEN: present (length {len(token)}, value never printed)")
    try:
        from fyers_apiv3 import fyersModel
    except ImportError:
        print("fyers_apiv3 not importable with this interpreter - use:")
        print("  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/fyers_token_check.py")
        return 4
    try:
        m = fyersModel.FyersModel(client_id=client, token=token, is_async=False, log_path="")
        r = m.get_profile()
        s = r.get("s")
        if s == "ok":
            d = r.get("data", {})
            safe = {k: d.get(k) for k in ("name", "fy_id", "display_name") if k in d}
            print(f"VERDICT: OK - token valid. Profile: {safe}")
            return 0
        else:
            print(f"VERDICT: REJECTED - s={s} code={r.get('code')} msg={str(r.get('message'))[:120]}")
            print("Fix: run scripts/refresh_token.py and place the fresh token in .env, OR set FYERS_PIN (+ FYERS_TOTP_KEY) for unattended refresh.")
            return 2
    except Exception as e:
        print(f"VERDICT: ERROR - {type(e).__name__}: {str(e)[:160]}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
