"""TDD for tools/fetch_bhavcopy.py — a LOCAL http server, never the real NSE.

Asserts the three contracts that matter:
  1. 404 -> status "not_published" (NOT an error exit) and NO file written;
  2. 200 -> the file is written into the bhavcopy dir, atomic, with its sha256 logged;
  3. an existing file is never overwritten ("already_present", bytes unchanged).
"""
import datetime as dt
import http.server
import json
import os
import socketserver
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import fetch_bhavcopy as fb  # noqa: E402

PAYLOAD = b"SYMBOL, SERIES, DATE1, PREV_CLOSE\nTEST, EQ, 26-Sep-2026, 100\n"


class Handler(http.server.BaseHTTPRequestHandler):
    state = {"calls": 0}

    def do_GET(self):  # noqa: N802
        Handler.state["calls"] += 1
        # 404 unless the client explicitly asks for the not_published fixture
        if self.path.startswith("/missing/"):
            self.send_error(404)
            return
        if self.path.endswith(".csv"):
            self.send_response(200)
            self.send_header("Content-Length", str(len(PAYLOAD)))
            self.end_headers()
            self.wfile.write(PAYLOAD)
        else:
            self.send_error(404)

    def log_message(self, *_args):
        pass


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="bhavcopy_test_")
    old_bhav, old_log = fb.BHAV, fb.LOG
    fb.BHAV = os.path.join(tmp, "bhavcopy")
    fb.LOG = os.path.join(tmp, "fetch_log.jsonl")
    os.makedirs(fb.BHAV, exist_ok=True)
    day = dt.date(2026, 9, 26)
    name = fb.target_name(day)
    results = []

    srv = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/"
    # the 404 path is served only under /missing/ so a real .csv name still 200s
    missing = f"http://127.0.0.1:{port}/missing/"

    try:
        # 1. 404 on a missing session -> not_published (not an error exit)
        fb.fetch(dt.date(2026, 9, 27), base_url=missing, retries=1)
        logs = [json.loads(l) for l in open(fb.LOG, encoding="utf-8") if l.strip()]
        r404 = [x for x in logs if x.get("status") == "not_published"]
        results.append(("404 -> not_published, not an error", len(r404) == 1, r404[:1]))

        # 2. 200 -> file written, sha logged, contents exact
        rec = fb.fetch(day, base_url=base, retries=1)
        dest = os.path.join(fb.BHAV, name)
        ok_exists = os.path.exists(dest)
        ok_bytes = ok_exists and open(dest, "rb").read() == PAYLOAD
        ok_sha = ok_exists and rec.get("sha256") == fb.sha256_of(dest)
        results.append(("200 -> file written with exact bytes", ok_exists and ok_bytes, {"bytes": rec.get("bytes")}))
        results.append(("200 -> sha256 recorded matches the file", ok_sha, rec.get("sha256", "")[:16]))
        results.append(("no .part file left behind", not os.path.exists(dest + ".part"), True))

        # 3. existing file is never overwritten
        with open(dest, "wb") as fh:
            fh.write(b"SENTINEL")
        before = os.path.getsize(dest)
        rec2 = fb.fetch(day, base_url=base, retries=1)
        after = os.path.getsize(dest)
        results.append(("existing file -> already_present, bytes unchanged",
                        rec2.get("status") == "already_present" and before == after,
                        {"before": before, "after": after, "status": rec2.get("status")}))

        # 4. every attempt is logged (404, 200-download, then the no-overwrite run)
        logs = [json.loads(l) for l in open(fb.LOG, encoding="utf-8") if l.strip()]
        results.append(("every attempt appended to the fetch log",
                        len(logs) == 3 and [x["status"] for x in logs] ==
                        ["not_published", "downloaded", "already_present"],
                        [x["status"] for x in logs]))
    finally:
        srv.shutdown()
        fb.BHAV, fb.LOG = old_bhav, old_log

    passed = 0
    print("fetch_bhavcopy fixtures")
    for name_, ok, detail in results:
        print(f"  {'[PASS]' if ok else '[FAIL]'} {name_}  [{detail}]")
        passed += 1 if ok else 0
    print(f"RECEIPT: {passed} passed, {len(results) - passed} failed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
