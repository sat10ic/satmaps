#!/usr/bin/env python3
"""FYERS credential setter - writes tokens/PIN into ../.env via HIDDEN prompts.

The value you type is never echoed, never logged, never written anywhere except
the .env line itself. Use this instead of pasting secrets into any chat.

Usage (from the SatMaps repo):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/set_fyers_token.py

Prompts (each hidden; press Enter to keep the current value):
  1. FYERS_TOKEN          - the access token from scripts/refresh_token.py
  2. FYERS_REFRESH_TOKEN  - optional; the refresh token (extends unattended life)
  3. FYERS_PIN            - optional; enables the unattended refresh route
  4. FYERS_TOTP_KEY       - optional; needed only if the refresh token is stale

Prints only key names + lengths. Nothing else.
"""
import getpass
import sys
from pathlib import Path

ENV_PATH = Path("C:/Users/satta/Downloads/koreanguy/.env")
KEYS = ["FYERS_TOKEN", "FYERS_REFRESH_TOKEN", "FYERS_PIN", "FYERS_TOTP_KEY"]
LABEL = {
    "FYERS_TOKEN": "access token (from scripts/refresh_token.py)",
    "FYERS_REFRESH_TOKEN": "refresh token (optional, Enter to keep)",
    "FYERS_PIN": "FYERS PIN (optional - enables unattended refresh)",
    "FYERS_TOTP_KEY": "TOTP secret key (optional - only if refresh token is stale)",
}


def main() -> int:
    if not ENV_PATH.exists():
        print(f"FATAL: {ENV_PATH} not found")
        return 1
    raw = ENV_PATH.read_text(encoding="utf-8", errors="replace")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)

    updates = {}
    for k in KEYS:
        try:
            v = getpass.getpass(f"{k} - {LABEL[k]}: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAborted - nothing written.")
            return 1
        if v:
            updates[k] = v

    if not updates:
        print("No values entered - nothing written.")
        return 0

    out, seen = [], set()
    for line in lines:
        k = line.split("=", 1)[0].strip() if "=" in line else None
        if k in updates:
            out.append(f"{k}={updates[k]}")
            seen.add(k)
        else:
            out.append(line)
    for k, v in updates.items():  # keys that were missing entirely
        if k not in seen:
            out.append(f"{k}={v}")

    ENV_PATH.write_text(nl.join(out), encoding="utf-8", newline="")
    print("WROTE (values never shown):")
    for k, v in updates.items():
        print(f"  {k}: length {len(v)}")
    print("Next: run tools/fyers_token_check.py to verify, then the S-39 probe.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
