#!/usr/bin/env python3
"""FYERS complete-login helper - auth_code (or redirect URL) -> tokens -> .env.

One hidden prompt: paste the FULL redirect URL (or just the auth_code) you got
after logging in via the auth URL. The script exchanges it locally (secret never
leaves .env), then writes FYERS_TOKEN + FYERS_REFRESH_TOKEN into ../.env.
Values are never printed.

Usage (from the SatMaps repo):
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/fyers_complete_login.py
"""
import getpass
import hashlib
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import requests

ENV_PATH = Path("C:/Users/satta/Downloads/koreanguy/.env")
URL = "https://api-t1.fyers.in/api/v3/validate-authcode"


def load_env(path):
    env = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def extract_code(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    if "auth_code=" not in raw:
        return raw
    try:
        return (parse_qs(urlparse(raw).query).get("auth_code") or [""])[0].strip()
    except Exception:
        return raw


def update_env(updates: dict) -> None:
    raw = ENV_PATH.read_text(encoding="utf-8", errors="replace")
    nl = "\r\n" if "\r\n" in raw else "\n"
    out, seen = [], set()
    for line in raw.split(nl):
        k = line.split("=", 1)[0].strip() if "=" in line else None
        if k in updates:
            out.append(f"{k}={updates[k]}")
            seen.add(k)
        else:
            out.append(line)
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")
    ENV_PATH.write_text(nl.join(out), encoding="utf-8", newline="")


def main() -> int:
    env = load_env(ENV_PATH)
    app_id = env.get("FYERS_CLIENT_ID", "")
    secret = env.get("FYERS_SECRET_ID", "")
    if not app_id or not secret:
        print("FATAL: FYERS_CLIENT_ID / FYERS_SECRET_ID missing from .env")
        return 1
    try:
        raw = getpass.getpass("Paste the FULL redirect URL (or just the auth_code): ")
    except (KeyboardInterrupt, EOFError):
        print("\nAborted.")
        return 1
    code = extract_code(raw)
    if not code:
        print("No auth_code found in the input.")
        return 1
    app_id_hash = hashlib.sha256(f"{app_id}:{secret}".encode()).hexdigest()
    try:
        r = requests.post(
            URL,
            json={"grant_type": "authorization_code", "appIdHash": app_id_hash, "code": code},
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        d = r.json()
    except Exception as e:
        print(f"Request failed: {type(e).__name__}: {str(e)[:140]}")
        return 1
    if d.get("s") != "ok" or not d.get("access_token"):
        print(f"Exchange REJECTED: code={d.get('code')} msg={str(d.get('message'))[:140]}")
        print("Auth codes are single-use and short-lived - re-open the auth URL and try again.")
        return 1
    upd = {"FYERS_TOKEN": d["access_token"]}
    if d.get("refresh_token"):
        upd["FYERS_REFRESH_TOKEN"] = d["refresh_token"]
    update_env(upd)
    print("OK - tokens written to .env (values never shown):")
    for k, v in upd.items():
        print(f"  {k}: length {len(v)}")
    print("Next: tools/fyers_token_check.py to verify, then the S-39 probe runs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
