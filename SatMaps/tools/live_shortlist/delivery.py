#!/usr/bin/env python3
"""S-33 private Telegram event delivery - dry-run first. Stdlib only.

Contract highlights (spec design/DELAYED_SHORTLIST_MONITOR_SPEC_2026-10-02.md sec S-33):
- enabled=false by default; real Bot API send requires: enabled + token + chat id
  (from environment only) + explicit owner test authorization. Otherwise the real
  transport is never called; dry-run outbox + decisions are still produced.
- tokens/chat ids never appear in logs, state, outbox (redacted destination only)
  or repository files.
- queue event-state changes only; recorded-position invalidation is prioritized
  ahead of optional setup alerts.
- dedup by persisted deterministic event identity (content hash).
- configurable cooldown never suppresses a distinct invalidation.
- bounded retries, 429 retry_after honoured, backoff sleeps injected (tests use a
  fake clock); reconnect drops stale backlog instead of replay-flooding.
- Telegram network acknowledgement is not evidence the user saw or acted on the
  alert; ambiguous timeouts can duplicate, so messages carry the event ID and the
  disclosure - no exactly-once promise.
"""
import hashlib
import heapq
import json
import os
from datetime import datetime, timezone

DEFAULTS = {
    "cooldown_seconds": 300,
    "max_age_seconds": 900,
    "max_attempts": 3,
    "backoff_seconds": [1, 4, 16],
}

TOKEN_ENV = "SATMAPS_TELEGRAM_TOKEN"
CHAT_ENV = "SATMAPS_TELEGRAM_CHAT"


def utcnow():
    return datetime.now(timezone.utc)


def _parse_ts(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def make_event_id(symbol, series, kind, exchange_ts, plan_version, setup_version):
    """Deterministic content-derived identity: the same observation can never be
    double-sent, and a distinct invalidation always has a distinct identity."""
    basis = "|".join([str(symbol), str(series), str(kind), str(exchange_ts),
                      str(plan_version), str(setup_version)])
    return "evt-" + hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]


def is_invalidation(event):
    kind = str(event.get("kind", "")).upper()
    return bool(event.get("invalidation")) or kind.startswith(("INVALID", "BROKEN", "STOP"))


def redact_destination(chat_id):
    s = str(chat_id or "")
    return ("chat:***" + s[-2:]) if len(s) >= 2 else "chat:***"


def parse_retry_after(response):
    """Extract 429 retry_after from a Telegram-style error body; None if absent."""
    try:
        body = response.get("body") or {}
        params = body.get("parameters") or {}
        ra = params.get("retry_after")
        return int(ra) if ra is not None else None
    except (TypeError, ValueError, AttributeError):
        return None


class TelegramTransport:
    """Real Bot API transport. Only constructed/used when fully enabled+authorized;
    never exercised by the test suite."""

    def __init__(self, token):
        self._token = token  # never logged or persisted

    def __call__(self, method, payload):
        import urllib.request  # local import: unreachable in dry-run/tests
        url = "https://api.telegram.org/bot" + self._token + "/" + method
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return {"ok": resp.status == 200, "status": resp.status,
                        "body": json.loads(resp.read().decode("utf-8") or "{}")}
        except Exception as e:  # noqa: BLE001 - network boundary
            status = getattr(e, "code", None)
            body = {}
            try:
                body = json.loads(e.read().decode("utf-8") or "{}")  # HTTPError
            except Exception:  # noqa: BLE001
                pass
            return {"ok": False, "status": status, "body": body, "error": type(e).__name__}


class Delivery:
    def __init__(self, config, transport=None, state_path=None, outbox_path=None,
                 clock=None, sleep=None, dry_run=False):
        self.cfg = {**DEFAULTS, **(config.get("delivery") or {})}
        self.enabled = bool(self.cfg.get("enabled"))
        self.transport = transport
        self.state_path = state_path
        self.outbox_path = outbox_path
        self.clock = clock or utcnow
        self.sleep = sleep or (lambda s: None)
        self.dry_run = bool(dry_run)
        self.queue = []
        self._qseq = 0
        self.paused = False
        self.killed = False
        self.counts = {"queued": 0, "sent": 0, "deduped": 0, "stale": 0, "cooled": 0,
                       "failed": 0, "held": 0, "dropped_on_reconnect": 0}
        self._state = {"dedup": [], "last_sent_at": {}}
        if self.state_path and os.path.exists(self.state_path):
            try:
                self._state.update(json.load(open(self.state_path, encoding="utf-8")))
            except (OSError, ValueError):
                pass

    # ---- config / credentials -------------------------------------------------
    def credentials_present(self):
        return bool(os.environ.get(TOKEN_ENV)) and bool(os.environ.get(CHAT_ENV))

    def send_permitted(self):
        return (self.enabled and self.credentials_present()
                and bool(self.cfg.get("owner_test_authorized")) and not self.killed)

    # ---- state ----------------------------------------------------------------
    def _save_state(self):
        if not self.state_path:
            return
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        json.dump(self._state, open(self.state_path, "w", encoding="utf-8"))

    def _outbox(self, entry):
        if not self.outbox_path:
            return
        os.makedirs(os.path.dirname(self.outbox_path), exist_ok=True)
        with open(self.outbox_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # ---- submission -----------------------------------------------------------
    def submit(self, event, observed=None, plan=None):
        """Queue an event-state change. Returns a decision dict."""
        now = self.clock()
        eid = event.get("event_id") or make_event_id(
            event.get("symbol"), event.get("series"), event.get("kind"),
            event.get("exchange_ts"), event.get("plan_version"), event.get("setup_version"))
        if eid in self._state["dedup"]:
            self.counts["deduped"] += 1
            return {"event_id": eid, "decision": "deduped"}
        age = None
        if event.get("exchange_ts"):
            age = (now - _parse_ts(event["exchange_ts"])).total_seconds()
        if age is not None and age > self.cfg["max_age_seconds"]:
            self.counts["stale"] += 1
            return {"event_id": eid, "decision": "stale", "age_seconds": int(age)}
        if not is_invalidation(event):
            key = str(event.get("symbol")) + ":" + str(event.get("kind"))
            last = self._state["last_sent_at"].get(key)
            if last is not None and (now - _parse_ts(last)).total_seconds() < self.cfg["cooldown_seconds"]:
                self.counts["cooled"] += 1
                return {"event_id": eid, "decision": "cooled"}
        self._qseq += 1
        prio = 0 if is_invalidation(event) else 1
        heapq.heappush(self.queue, (prio, self._qseq, {"event": dict(event, event_id=eid),
                                                       "observed": observed or {}, "plan": plan or {},
                                                       "age_seconds": int(age) if age is not None else None}))
        ckey = str(event.get("symbol")) + ":" + str(event.get("kind"))
        self._state["last_sent_at"][ckey] = now.isoformat()
        self._save_state()
        self.counts["queued"] += 1
        return {"event_id": eid, "decision": "queued", "priority": prio}

    # ---- message --------------------------------------------------------------
    def render(self, item):
        e, o, p = item["event"], item["observed"], item["plan"]
        age = item.get("age_seconds")
        age_txt = ("age " + str(age) + "s") if age is not None else "age unknown"
        lines = [
            "[" + str(e.get("symbol", "?")) + " " + str(e.get("series", "")) + "] " + str(e.get("kind", "STATE")),
            "Event " + str(e.get("event_id")) + " - plan " + str(p.get("plan_version", "?")) + "/" + str(p.get("setup_version", "?")),
            "Observed " + str(e.get("kind", "state change")) + " at " + str(e.get("price", o.get("ltp", "?"))) +
            " (exchange ts " + str(e.get("exchange_ts", o.get("exchange_ts", "?"))) + ", " + age_txt +
            ", source " + str(e.get("source", "?")) + ")",
            "State/reason: " + str(e.get("reason", "observed state change")),
            "Check the current broker quote before any action; this is a monitoring observation, not a buy/sell instruction or executable certainty.",
            "Delivery note: Telegram acknowledgement is not evidence you saw or acted on this alert; an ambiguous timeout may produce a duplicate - the event ID above is the dedup key, not an exactly-once promise.",
        ]
        return "\n".join(lines)

    # ---- flush / retries ------------------------------------------------------
    def flush(self, dry_run=None):
        dry = self.dry_run if dry_run is None else bool(dry_run)
        if self.killed:
            return {"flushed": 0, "note": "delivery killed"}
        if self.paused:
            for _, _, item in self.queue:
                self.counts["held"] += 1
                self._outbox({"at": self.clock().isoformat(), "event_id": item["event"]["event_id"],
                              "decision": "held", "reason": "paused", "dry_run": dry})
            self.queue = []
            return {"flushed": 0, "note": "paused"}
        if not dry and not self.send_permitted():
            reason = "disabled" if not self.enabled else ("no credentials" if not self.credentials_present() else "not owner-authorized")
            for _, _, item in self.queue:
                self.counts["held"] += 1
                self._outbox({"at": self.clock().isoformat(), "event_id": item["event"]["event_id"],
                              "decision": "held", "reason": reason, "dry_run": False})
            self.queue = []
            return {"flushed": 0, "note": "held: " + reason}
        sent = 0
        while self.queue:
            _, _, item = heapq.heappop(self.queue)
            ok = self._attempt(item, dry)
            if ok:
                sent += 1
        return {"flushed": sent}

    def _attempt(self, item, dry):
        eid = item["event"]["event_id"]
        text = self.render(item)
        chat = os.environ.get(CHAT_ENV, "") if not dry else "(dry-run)"
        if dry:
            self.counts["sent"] += 1
            self._state["dedup"].append(eid)
            self._save_state()
            self._outbox({"at": self.clock().isoformat(), "event_id": eid, "decision": "would_send",
                          "dry_run": True, "to_redacted": "(dry-run)", "text": text})
            return True
        attempts = 0
        for idx in range(self.cfg["max_attempts"]):
            attempts += 1
            resp = self.transport("sendMessage", {"chat_id": os.environ.get(CHAT_ENV),
                                                  "text": text, "disable_notification": False}) or {}
            if resp.get("ok"):
                self.counts["sent"] += 1
                self._state["dedup"].append(eid)
                key = str(item["event"].get("symbol")) + ":" + str(item["event"].get("kind"))
                self._state["last_sent_at"][key] = self.clock().isoformat()
                self._save_state()
                self._outbox({"at": self.clock().isoformat(), "event_id": eid, "decision": "sent",
                              "dry_run": False, "to_redacted": redact_destination(chat), "attempts": attempts})
                return True
            retry_after = parse_retry_after(resp) if resp.get("status") == 429 else None
            if idx < self.cfg["max_attempts"] - 1:
                delay = retry_after if retry_after is not None else self.cfg["backoff_seconds"][min(idx, 2)]
                self.sleep(delay)
        self.counts["failed"] += 1
        self._outbox({"at": self.clock().isoformat(), "event_id": eid, "decision": "failed",
                      "dry_run": False, "attempts": attempts})
        return False

    # ---- controls -------------------------------------------------------------
    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def kill(self):
        self.killed = True
        self.paused = True
        self.queue = []

    def on_reconnect(self):
        """Drop stale backlog instead of replay-flooding after a reconnect."""
        now = self.clock()
        keep, dropped = [], 0
        for prio, seq, item in self.queue:
            ts = item["event"].get("exchange_ts")
            if ts and (now - _parse_ts(ts)).total_seconds() > self.cfg["max_age_seconds"]:
                dropped += 1
            else:
                keep.append((prio, seq, item))
        self.queue = keep
        self.counts["dropped_on_reconnect"] += dropped
        return {"dropped": dropped, "kept": len(keep)}

    def summary(self):
        return dict(self.counts)
