"""Cluster Radar notifications: what reaches the owner, once, in plain words.

POLICY (config/notify.json, every knob is editable; none of it touches the radar's state thresholds or score):
  * only EMERGING and EXIT_WATCH transitions of the latest session notify (never COOLING; it stays in alerts.json and the digest)
  * lenses: sub-industry, super-theme, and emergent clusters that passed the radar's null calibration (nullPassed); not industry
  * ONE STORY, ONE NOTIFICATION: events of the same session and state whose member sets overlap (Jaccard >= 0.5, or one set inside the
    other) are merged; the highest-priority lens (super > sub > emergent > industry) is the headline and the others are listed as
    "Also seen as ...". The cap counts stories, not lens rows. The digest merges the same way.
  * at most `max_per_session` (5) stories, ranked: states_first (EXIT_WATCH: an exit must not lose a slot to an entry just because a
    fading group's score is low), then score desc, then lens priority, then name
  * per-group cooldown: a story is skipped when any of its groups was notified in the same state within `cooldown_days`
  * ONE digest message per session lists every story (all states, all lenses, nothing capped by the policy)
WORDING: plain sentences anyone can act on; ADR units and rule text appear only in the log's "detail" lines.
Channels: log (always on, logs/alerts.log), toast (Windows native via PowerShell + Windows.UI.Notifications, default ON),
telegram (only if enabled in config AND TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID exist in koreanguy/.env; default OFF; secrets are never
printed, logged or stored). Each notification is its own toast / telegram message; the digest is one more.
Dedupe: session|group|state keys and the per-group last-notified dates live in logs/notify_sent.json. --dry-run prints what WOULD be
sent and touches nothing (no toast, no HTTP request, no log line, no state write).

Run (from SatMaps):  <python> web/tools/notify.py [--dry-run] [--session YYYY-MM-DD]"""
from __future__ import annotations

import argparse, base64, datetime as dt, json, os, subprocess, sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CONFIG = os.path.join(ROOT, "config", "notify.json")
TOAST_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"   # a registered AppUserModelID
SENT_KEEP = 3000
TOAST_MAX_CHARS = 220
DEFAULT_POLICY = dict(notify_states=["EMERGING", "EXIT_WATCH"], notify_lenses=["sub", "super", "emergent"], emergent_requires_null_pass=True,
                      max_per_session=5, max_new_events=5, states_first=["EXIT_WATCH"], lens_priority=["super", "sub", "emergent", "industry"],
                      cooldown_days=7, merge_jaccard=0.5)
DEFAULT_DIGEST = dict(enabled=True, channels=["log", "toast", "telegram"], max_lines=40)
LENS_WORDS = {"super": "theme", "sub": "sub-industry", "emergent": "data-found cluster", "industry": "industry"}
STATE_ORDER = {"EXIT_WATCH": 0, "EMERGING": 1, "COOLING": 2}
PLAIN_NAMES = {   # taxonomy name -> everyday name; the owner can extend or override this in config/notify.json "plain_names"
    "Computers - Software & Consulting": "IT", "IT - Software": "IT", "IT - Services": "IT services", "IT Enabled Services": "IT services",
    "Public Sector Bank": "PSU banks", "Private Sector Bank": "Private banks", "PSU Banks & PSU Lenders": "PSU banks and lenders", "Banks": "Banks",
    "Pharmaceuticals": "Pharma", "Pharmaceuticals & Biotechnology": "Pharma", "Aerospace & Defense": "Defence", "Defence & Shipbuilding": "Defence",
    "Cement & Cement Products": "Cement", "Residential, Commercial Projects": "Real estate", "Telecom - Cellular & Fixed line services": "Telecom",
    "Non Banking Financial Company (NBFC)": "NBFCs", "Auto Components & Equipments": "Auto parts", "Passenger Cars & Utility Vehicles": "Cars",
    "Housing Finance Company": "Housing finance", "Heavy Electrical Equipment": "Heavy electricals", "Hotels & Resorts": "Hotels",
    "E-Retail/ E-Commerce": "E-commerce", "Refineries & Marketing": "Oil refiners", "Stockbroking & Allied": "Brokers", "Capital Markets": "Capital markets",
    "Iron & Steel": "Steel", "Iron & Steel Products": "Steel products", "Tea & Coffee": "Tea and coffee", "Dairy Products": "Dairy",
    "Other Agricultural Products": "Farm products", "Agri & Rural Staples": "Agri and rural staples", "Breweries & Distilleries": "Liquor and spirits"}


def _p(path):
    return path if os.path.isabs(path) else os.path.abspath(os.path.join(ROOT, path))


def load_config(path=CONFIG):
    cfg = json.load(open(path, encoding="utf-8"))
    cfg.setdefault("channels", {})["log"] = {"enabled": True}      # log is always on
    cfg["policy"] = {**DEFAULT_POLICY, **cfg.get("policy", {})}
    cfg["digest"] = {**DEFAULT_DIGEST, **cfg.get("digest", {})}
    cfg["plain_names"] = {**PLAIN_NAMES, **cfg.get("plain_names", {})}
    return cfg


def load_env(path):
    """KEY->VALUE for the two Telegram keys only (nothing else is read out of .env)."""
    keep, out = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"), {}
    try:
        for line in open(path, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k in keep:
                v = v.strip().strip('"').strip("'")
                if v:
                    out[k] = v
    except OSError:
        pass
    return out


def event_key(e):
    if e.get('type') == 'POSITION' or e.get('lens') == 'position':
        # state is the action class (EXIT / TRIM / HARD_STOP); action is free-form prose in W6.
        return f"POSITION|{e['session']}|{e.get('symbol') or e['name']}|{e['state']}"
    return f"{e['session']}|{e['group']}|{e['state']}"


def load_alerts(path):
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None, []
    return d.get("latestSession"), d.get("events", [])


def load_state(path):
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return [], {}, {}
    return list(d.get("sent", [])), dict(d.get("last", {})), dict(d.get("seen", {}))


def pending(events, session, sent):
    """Events of `session` whose key was not sent before (deduped within the batch too), all states and lenses."""
    seen, out = set(sent), []
    for e in events:
        k = event_key(e)
        if e["session"] != session or k in seen:
            continue
        seen.add(k); out.append(e)
    return out


def _days(a, b):
    return (dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days


# ---------------------------------------------------------------- one story, one notification
def overlaps(a, b, jaccard=0.5):
    """Member sets overlap when Jaccard >= `jaccard` or one set sits inside the other. Empty / missing sets never overlap."""
    a, b = set(a or ()), set(b or ())
    if not a or not b:
        return False
    inter = len(a & b)
    return inter == len(a) or inter == len(b) or inter / len(a | b) >= jaccard


def merge_stories(events, lens_priority, jaccard=0.5):
    """Connected components of same-session, same-state overlaps. The first event in priority order heads each component.
    Returns copies of the headline events with
    also=[{lens,name,group}], storyKeys=[event keys], storyGroups=['group|state'], storyScore=max score."""
    lp = list(lens_priority)
    order = sorted(events, key=lambda e: (e["session"], e["state"], lp.index(e["lens"]) if e["lens"] in lp else len(lp),
                                          -(e["score"] if e.get("score") is not None else -1e9), e["name"]))
    parent = list(range(len(order)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(order):
        for j in range(i):
            b = order[j]
            if a['session'] == b['session'] and a['state'] == b['state'] and overlaps(a.get('members'), b.get('members'), jaccard):
                left, right = root(i), root(j)
                parent[max(left, right)] = min(left, right)
    components = {}
    for i, e in enumerate(order):
        components.setdefault(root(i), []).append(e)
    out = []
    for component in components.values():
        h, al = component[0], component[1:]
        sc = [x["score"] for x in [h] + al if x.get("score") is not None]
        out.append(dict(h, also=[dict(lens=x["lens"], name=x["name"], group=x["group"]) for x in al],
                        storyKeys=[event_key(x) for x in [h] + al], storyGroups=[f"{x['group']}|{x['state']}" for x in [h] + al],
                        storyScore=max(sc) if sc else None, storyEvents=[h] + al))
    return out


def select_notifications(events, policy, last):
    """(notify, dropped): the capped, ranked, cooled-down STORIES of one session and [(event, why)] for the rest.
    `last` = {'group|state': 'YYYY-MM-DD'} of previous notifications (not mutated)."""
    pol = {**DEFAULT_POLICY, **policy}
    ok, dropped = [], []
    for e in events:
        if e["state"] not in pol["notify_states"]:
            dropped.append((e, "state not notified")); continue
        if e["lens"] == "emergent" and pol["emergent_requires_null_pass"] and e.get("nullPassed") is not True:
            dropped.append((e, "emergent cluster did not pass null calibration")); continue
        ok.append(e)
    live = []
    for st in merge_stories(ok, pol["lens_priority"], pol["merge_jaccard"]):      # all lenses merge; the HEADLINE lens must be a notified one
        if st["lens"] not in pol["notify_lenses"]:
            dropped.append((st, "lens not notified")); continue
        hit = next((last[k] for k in st["storyGroups"] if k in last and _days(st["session"], last[k]) < pol["cooldown_days"]), None)
        if hit:
            dropped.append((st, f"cooldown ({hit})")); continue
        live.append(st)
    sf, lp = pol["states_first"], pol["lens_priority"]
    live.sort(key=lambda s: (0 if s["state"] in sf else 1, -(s["storyScore"] if s["storyScore"] is not None else -1e9),
                             lp.index(s["lens"]) if s["lens"] in lp else len(lp), s["name"]))
    keep = live[:pol["max_per_session"]]
    dropped += [(s, f"over the cap of {pol['max_per_session']}") for s in live[pol["max_per_session"]:]]
    return keep, dropped


def policy_over_sessions(events, policy):
    """Replay the policy over a whole alerts list (chronological). {session: dict(before, after)}: events vs stories notified."""
    last, out = {}, {}
    for s in sorted({e["session"] for e in events}):
        day = [e for e in events if e["session"] == s]
        keep, _ = select_notifications(day, policy, last)
        for st in keep:
            for k in st["storyGroups"]:
                last[k] = s
        out[s] = dict(before=len(day), after=len(keep))
    return out


# ---------------------------------------------------------------- W2 event alerts (ranked below POSITION, above cluster stories)
ARCHETYPE_WORDS = {"dEP": "delayed-EP", "EP": "EP", "EP_SPRING": "EP spring", "UR_PULLBACK": "trend pullback",
                   "STRETCH_SNAPBACK": "stretch snapback", "IPO": "IPO"}
TRIGGER_WORDS = {"dEP-A": "flag break above", "dEP-B": "break above", "RECLAIM_CLOSE": "reclaim above"}
NEW_KIND_ORDER = {"RESULTS_TOMORROW": 0, "SETUP_READY": 1, "THEME_ROLLING": 2}
NEW_EVENT_CHANNELS = ["log", "toast", "telegram"]


def _doc(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _session_of(doc):
    if not isinstance(doc, dict):
        return None
    v = doc.get("session") or doc.get("asof") or (doc.get("meta") or {}).get("session")
    return None if v is None else str(v)[:10]


def _money(x):
    try:
        return f"₹{float(x):g}"
    except (TypeError, ValueError):
        return None


def _sessions_ahead(row, session):
    n = row.get("sessionsAhead")
    if isinstance(n, int):
        return n
    day = str(row.get("meetingDate") or "")[:10]
    if len(day) < 10:
        return None
    try:
        import stamps
        return stamps.sessions_between(session, day)
    except Exception:  # noqa: BLE001 - no calendar: the row simply cannot be timed
        return None


def _event(kind, session, who, title, lines, detail=None):
    return dict(kind=kind, session=session, key=f"{kind}|{session}|{who}", title=title, lines=lines, detail=list(detail or []))


def setup_ready_alerts(doc, session, seen):
    """SETUP_READY: an archetypes candidate that has just reached TRIGGER_READY (previous run saw another status, or this is the
    first run). `seen` = {'SETUP_READY': {symbol: {'session', 'status'}}} from the last run; same-session re-runs stay eligible so a
    capped alert is not swallowed. Untested by design: the wording never says buy."""
    if _session_of(doc) != session:
        return []
    prev_all = (seen or {}).get("SETUP_READY") or {}
    regime = str((doc.get("regime") or {}).get("state") or "").upper()
    out = []
    for c in doc.get("candidates") or []:
        if not isinstance(c, dict) or not c.get("s") or c.get("status") != "TRIGGER_READY":
            continue
        sym = c["s"]
        prev = prev_all.get(sym) or {}
        if prev.get("status") == "TRIGGER_READY" and str(prev.get("session") or "")[:10] != session:
            continue  # already ready before tonight: not a new event
        trig = c.get("trigger") or {}
        word = ARCHETYPE_WORDS.get(c.get("archetype"), str(c.get("archetype") or "setup"))
        move = TRIGGER_WORDS.get(trig.get("type"), "trigger above")
        price, stop = _money(trig.get("price")), _money((c.get("stop") or {}).get("price"))
        line = f"{sym}: {word} {move} {price}" + (f", stop {stop}" if stop else "") + "."
        line += " Untested setup, watch-only in a FLUSH market." if regime == "FLUSH" else " Untested setup, watch only."
        out.append(_event("SETUP_READY", session, sym, f"{sym} setup ready", [line],
                          [f"{c.get('archetype')} {c.get('status')}: {c.get('why') or ''}"]))
    return out


def theme_rolling_alerts(doc, session, cfg):
    """THEME_ROLLING: a theme that was hot and whose settled exit pressure has just moved to ROLLING_OVER
    (theme_tells.json marks the session it moved with exitPressure.changed)."""
    if _session_of(doc) != session:
        return []
    out = []
    for gid, t in (doc.get("themes") or {}).items():
        ep = (t or {}).get("exitPressure") or {}
        if ep.get("state") != "ROLLING_OVER" or ep.get("changed") is not True:
            continue
        if not ep.get("eligible") or not ep.get("hot"):
            continue
        name = plain_name(t.get("name") or gid, cfg)
        sector = name if (name.isupper() or len(name) <= 4) else name.lower()
        n, of = ep.get("on"), ep.get("of", 4)
        lines = [f"{name} is rolling over: {n} of {of} exit signs. If you hold {sector} stocks, take profits fast."]
        if ep.get("labels"):
            lines.append("Signs: " + "; ".join(ep["labels"]) + ".")
        out.append(_event("THEME_ROLLING", session, gid, f"{name} is rolling over", lines,
                          [f"{gid} [{t.get('lens')}] hot: {', '.join(ep.get('hot') or [])}"]))
    return out


def results_tomorrow_alerts(in_play, positions, setups, session):
    """RESULTS_TOMORROW: a financial-results meeting 0-1 sessions ahead for a held position (positions_copilot.json) or a snipe
    (setups.json snipes.candidates). No meeting row / no calendar = no alert."""
    held = {p.get("symbol") for p in ((positions or {}).get("positions") or []) if isinstance(p, dict) and p.get("symbol")}
    snipes = {c.get("s") for c in (((setups or {}).get("snipes") or {}).get("candidates") or []) if isinstance(c, dict) and c.get("s")}
    out = []
    for row in (in_play or {}).get("eventsAhead") or []:
        if not isinstance(row, dict) or not row.get("s"):
            continue
        if "financial result" not in str(row.get("purpose") or "").lower():
            continue
        away = _sessions_ahead(row, session)
        if away not in (0, 1):
            continue
        sym = row["s"]
        if sym not in held and sym not in snipes:
            continue
        when = "today" if away == 0 else "tomorrow"
        if sym in held:
            follow = ("You hold it: results land today; no fresh entry until the reaction is clear."
                      if away == 0 else "You hold it: decide before the close today; do not add into the print.")
        else:
            follow = ("It is on tonight's snipe list: no fresh entry today before the print."
                      if away == 0 else "It is on tonight's snipe list: no fresh entry before the print.")
        out.append(_event("RESULTS_TOMORROW", session, sym, f"{sym} results {when}",
                          [f"{sym} reports results {when}. {follow}"],
                          [f"meetingDate {row.get('meetingDate')}, intimated {row.get('intimated') or 'n/a'}, "
                           f"purpose '{row.get('purpose')}'"]))
    return out


def new_event_alerts(session, cfg, data_dir, seen):
    """(alerts, next_seen) for the three W2 kinds. Files default to the alerts file's own directory (web/public/data in the nightly);
    the config keys archetypes_file / theme_tells_file / in_play_file / positions_file / setups_file override them."""
    def path(key, name):
        v = cfg.get(key)
        return _p(v) if v else os.path.join(data_dir, name)

    arche = _doc(path("archetypes_file", "archetypes.json"))
    tells = _doc(path("theme_tells_file", "theme_tells.json"))
    in_play = _doc(path("in_play_file", "in_play.json"))
    positions = _doc(path("positions_file", "positions_copilot.json"))
    setups = _doc(path("setups_file", "setups.json"))
    next_seen = dict(seen or {})
    ready = dict(next_seen.get("SETUP_READY") or {})
    if _session_of(arche) == session:
        for c in arche.get("candidates") or []:
            if isinstance(c, dict) and c.get("s"):
                ready[c["s"]] = dict(session=session, status=c.get("status"))
    next_seen["SETUP_READY"] = ready
    alerts = (setup_ready_alerts(arche, session, seen)
              + results_tomorrow_alerts(in_play, positions, setups, session)
              + theme_rolling_alerts(tells, session, cfg))
    return alerts, next_seen


def rank_new_events(alerts, cap):
    """(keep, dropped): one shared cap, ranked RESULTS_TOMORROW > SETUP_READY > THEME_ROLLING, then by symbol / theme."""
    ranked = sorted(alerts, key=lambda a: (NEW_KIND_ORDER.get(a["kind"], 9), a["key"].rsplit("|", 1)[-1]))
    return ranked[:cap], ranked[cap:]


# ---------------------------------------------------------------- plain wording
def plain_name(name, cfg):
    pn = cfg.get("plain_names", PLAIN_NAMES)
    return " + ".join(pn.get(x.strip(), x.strip()) for x in str(name).split(" + "))


def _pct(x):
    return max(1, int(round(abs(x))))


def _exit_facts(e):
    """The plain-language reasons an exit watch fired, strongest first (never ADR units)."""
    out = []
    if e.get("leaderDdAdr") is not None and e["leaderDdAdr"] >= 1.5 and e.get("leaderDdPct") is not None:
        out.append(f"its top stocks are down about {_pct(e['leaderDdPct'])}% from their recent high")
    if e.get("exc3") is not None and e.get("medAdr") and e["exc3"] <= -1.5 * e["medAdr"]:
        out.append(f"the group is about {_pct(e['exc3'])}% behind the market over 3 days")
    if e.get("dist3") is not None and e["dist3"] >= 30:
        out.append("an unusual share of its stocks are closing weak")
    return out or ["its momentum is fading"]


def _also(e, cfg):
    al = e.get("also") or []
    if not al:
        return None
    return "Also seen as: " + ", ".join(f"{plain_name(x['name'], cfg)} ({LENS_WORDS.get(x['lens'], x['lens'])})" for x in al) + "."


def notification_message(e, cfg=None):
    """(title, lines, detail_lines) in plain words. EXIT_WATCH never mentions 'chasing' (an entry concept)."""
    cfg = cfg or dict(plain_names=PLAIN_NAMES)
    if e.get('type') == 'POSITION' or e.get('lens') == 'position':  # W6
        from copilot import alert_message
        title, lines = alert_message(e)
        return title, lines, []
    nm = plain_name(e["name"], cfg)
    ld = [x["s"] for x in (e.get("leaders") or [])]
    if e["state"] == "EXIT_WATCH":
        title = f"{nm} is losing steam"
        facts = _exit_facts(e)[:2]
        lines = [f"{facts[0][0].upper() + facts[0][1:]}" + (f"; {facts[1]}" if len(facts) > 1 else "") +
                 ". If you hold any: tighten stops or take some profit."]
        if ld:
            lines.append("Leaders: " + ", ".join(ld[:3]) + ".")
    elif e["state"] == "EMERGING":
        title = f"{nm} is moving together"
        n, k, u = e.get("n"), e.get("accK"), e.get("upK")
        stats = (f"{k} of {n} stocks rising with strong closes" if k and n else f"{u} of {n} stocks rising" if u and n else
                 f"{n} stocks moving in step" if n else "its stocks are moving in step")
        calm = [x["s"] for x in (e.get("leaders") or []) if not x.get("chasing")][:3]
        watch = f"Watch the leaders for a first pullback: {', '.join(calm)}." if calm else "Leaders already stretched, wait for a pullback."
        lines = [f"{stats[0].upper() + stats[1:]}. {watch}"]
    else:
        title = f"{nm} is cooling off"
        lines = ["Its recent run is fading. Nothing to do unless you hold it."]
    al = _also(e, cfg)
    if al:
        lines.append(al)
    detail = [f"{x['state']} {x['name']} [{x['lens']}] score {x.get('score')}: {x.get('reason') or ''}"
              + (f" | leaderDd {x['leaderDdAdr']} ADR, group ADR {x['medAdr']}%" if x.get("leaderDdAdr") is not None else "")
              for x in e.get("storyEvents", [e])]
    return title, lines, detail


def _names(stories, cfg, cap=6):
    seen = []
    for s in stories:
        n = plain_name(s["name"], cfg)
        if n not in seen:
            seen.append(n)
    return ", ".join(seen[:cap]) + (", ..." if len(seen) > cap else "")


def _group_word(n):
    return f"{n} group" if n == 1 else f"{n} groups"


def _digest_stories(events, cfg):
    events = [e for e in events if e["state"] in STATE_ORDER]
    stories = merge_stories(events, cfg["policy"]["lens_priority"], cfg["policy"]["merge_jaccard"])
    return stories


def _digest_order(stories):
    return sorted(stories, key=lambda s: (STATE_ORDER.get(s["state"], 9), -(s["storyScore"] if s["storyScore"] is not None else -1e9), s["name"]))


def digest_message(events, cfg):
    """(title, lines, detail_lines). Headline: 'Tonight: 2 groups losing steam (IT, PSU banks), 0 new groups moving.'"""
    cap = int(cfg["digest"]["max_lines"])
    stories = _digest_stories(events, cfg)
    by = {k: [s for s in stories if s["state"] == k] for k in STATE_ORDER}
    ex, em, co = by["EXIT_WATCH"], by["EMERGING"], by["COOLING"]
    parts = [f"{_group_word(len(ex))} losing steam" + (f" ({_names(ex, cfg)})" if ex else ""),
             f"{len(em)} new {'group' if len(em) == 1 else 'groups'} moving" + (f" ({_names(em, cfg)})" if em else "")]
    if co:
        parts.append(f"{len(co)} cooling off ({_names(co, cfg)})")
    title = "Tonight: " + ", ".join(parts) + "."
    ordered = _digest_order(stories)
    lines, detail = [], []
    for s in ordered[:cap]:
        t, ls, dt_ = notification_message(s, cfg)
        lines.append(f"{t} - {ls[0]}" + (f" ({ls[-1][0].lower() + ls[-1][1:]})" if s.get("also") else ""))
        detail += dt_
    if len(ordered) > cap:
        lines.append(f"(+{len(ordered) - cap} more in web/public/data/alerts.json)")
    return title, lines, detail


# ---------------------------------------------------------------- channels
def send_log(title, lines, path, details=()):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"{stamp} {title}\n")
        for ln in lines:
            fh.write(f"    {ln}\n")
        for ln in details:
            fh.write(f"    detail: {ln}\n")


def toast_script(title, body, app_id=TOAST_APP_ID):
    xml = (f"<toast><visual><binding template=\"ToastGeneric\"><text>{escape(title)}</text>"
           f"<text>{escape(body[:TOAST_MAX_CHARS])}</text></binding></visual></toast>")
    xml_ps = xml.replace("'", "''")
    return ("[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
            "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
            "$x = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
            f"$x.LoadXml('{xml_ps}')\n"
            "$t = New-Object Windows.UI.Notifications.ToastNotification $x\n"
            f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{app_id}').Show($t)\n")


def send_toast(title, lines, app_id=TOAST_APP_ID):
    """Returns (ok, detail). Windows PowerShell 5.1 only (it can load the WinRT toast types)."""
    if sys.platform != "win32":
        return False, "not windows"
    body = " ".join(lines[:3])
    enc = base64.b64encode(toast_script(title, body, app_id).encode("utf-16-le")).decode()
    try:
        r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        return False, type(e).__name__
    return r.returncode == 0, f"exit {r.returncode}"


def send_telegram(title, lines, creds):
    """Returns (ok, detail). Never includes the token in the detail."""
    import urllib.parse, urllib.request
    text = title + "\n" + "\n".join(lines)
    data = urllib.parse.urlencode({"chat_id": creds["TELEGRAM_CHAT_ID"], "text": text[:4000]}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{creds['TELEGRAM_BOT_TOKEN']}/sendMessage", data=data)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return 200 <= r.status < 300, f"http {r.status}"
    except Exception as e:                                   # URL (with token) lives inside the exception text: report class/code only
        return False, f"{type(e).__name__} {getattr(e, 'code', '')}".strip()


def run(dry_run=False, session=None, config_path=CONFIG, alerts_path=None, env_path=None, out=print, position_alerts_path=None):
    """Notify the latest session per the policy. Returns a report dict (also used by the tests)."""
    cfg = load_config(config_path)
    alerts_path = alerts_path or _p(cfg.get("alerts_file", "web/public/data/alerts.json"))
    latest, events = load_alerts(alerts_path)
    pos_latest, pos_events = load_alerts(position_alerts_path or _p(cfg.get('position_alerts_file', 'web/public/data/position_alerts.json')))
    pos_events += [e for e in events if e.get('type') == 'POSITION' or e.get('lens') == 'position']
    events = [e for e in events if e.get('type') != 'POSITION' and e.get('lens') != 'position']
    session = session or max([s for s in [latest, pos_latest] + [e['session'] for e in events + pos_events] if s], default=None)
    sent_path, log_path = _p(cfg.get("sent_file", "logs/notify_sent.json")), _p(cfg.get("log_file", "logs/alerts.log"))
    rep = dict(session=session, dry_run=dry_run, pending=0, notified=[], dropped=0, digest=False, channels={})
    if not session:
        out("notify: no alerts file / no events - nothing to send")
        return rep
    sent, last, seen = load_state(sent_path)
    todo = pending(events, session, sent)
    pos_todo = pending([e for e in pos_events if e.get('state') in ('EXIT', 'TRIM', 'HARD_STOP')], session, sent)
    pos_todo.sort(key=lambda e: (dict(HARD_STOP=0, EXIT=1, TRIM=2)[e['state']], e.get('symbol') or e['name']))
    rep['positions'] = [event_key(e) for e in pos_todo]
    # W2: the three event kinds share one cap, sit below POSITION and above the cluster stories, and dedupe per (kind, who, session).
    new_all, next_seen = new_event_alerts(session, cfg, os.path.dirname(alerts_path), seen)
    sent_set = set(sent)
    new_pending = [a for a in new_all if a['key'] not in sent_set]
    new_keep, new_over = rank_new_events(new_pending, int(cfg["policy"].get("max_new_events", 5)))
    rep['newEvents'], rep['newDropped'] = [a['key'] for a in new_keep], len(new_over)
    rep["pending"] = len(todo) + len(pos_todo) + len(new_pending)
    if not todo and not pos_todo and not new_pending:
        if not dry_run and next_seen != seen:   # keep the transition baseline current without inventing a notification
            os.makedirs(os.path.dirname(sent_path), exist_ok=True)
            json.dump(dict(sent=sent, last=last, seen=next_seen), open(sent_path, "w", encoding="utf-8"))
        out(f"notify: no new transitions for {session}")
        return rep
    keep, dropped = select_notifications(todo, cfg["policy"], last)
    rep["notified"], rep["dropped"] = [event_key(e) for e in keep], len(dropped)
    ch = cfg.get("channels", {})
    env = load_env(env_path or _p(cfg.get("env_file", "../.env"))) if ch.get('telegram', {}).get('enabled') else {}
    tg_on = bool(ch.get("telegram", {}).get("enabled")) and len(env) == 2
    if ch.get("telegram", {}).get("enabled") and not tg_on:
        out("notify: telegram enabled but TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing in .env - skipped")
    on = {"log": True, "toast": bool(ch.get("toast", {}).get("enabled")), "telegram": tg_on}
    # W6: independent position actions go first and never consume the cluster-story cap.
    msgs = [("POSITION", *notification_message(e, cfg), ["log", "toast", "telegram"], [event_key(e)]) for e in pos_todo]
    msgs += [(a["kind"], a["title"], a["lines"], a["detail"], NEW_EVENT_CHANNELS, [a["key"]]) for a in new_keep]
    msgs += [("notification", *notification_message(e, cfg), ["log", "toast", "telegram"], e['storyKeys']) for e in keep]
    dg = cfg["digest"]
    digest_stories = _digest_stories(todo, cfg)
    if dg.get("enabled") and digest_stories:
        digest_keys = [k for st in _digest_order(digest_stories)[:int(dg['max_lines'])] for k in st['storyKeys']]
        msgs.append(("digest", *digest_message(todo, cfg), list(dg.get("channels", [])), digest_keys))
    rep["digest"] = bool(dg.get("enabled") and digest_stories)
    if dry_run:
        for kind, title, lines, details, chans, keys in msgs:
            out(f"[dry-run] {kind}: {title}  -> " + ", ".join(c for c in chans if on.get(c)))
            for ln in lines:
                out(f"[dry-run]     {ln}")
        for e, why in dropped:
            out(f"[dry-run] digest only: {e['state']} {plain_name(e['name'], cfg)} [{e['lens']}] - {why}")
        for a in new_over:
            out(f"[dry-run] not sent (over the shared cap of {cfg['policy'].get('max_new_events', 5)}): {a['kind']} {a['key']}")
        out(f"[dry-run] {len(pos_todo)} position + {len(new_keep)} event + {len(keep)} cluster notification(s) + "
            f"{1 if dg.get('enabled') else 0} digest; {len(dropped)} item(s) digest-only (nothing sent, nothing written)")
        rep["channels"] = {n: "would-send" for n, v in on.items() if v}
        return rep
    res = {n: [] for n in on}
    delivered = set()
    for kind, title, lines, details, chans, keys in msgs:
        for name in chans:
            if not on.get(name):
                continue
            if name == "log":
                try:
                    send_log(f"[{kind}] {title}", lines, log_path, details)
                except OSError:
                    res[name].append('failed (log write)')
                    continue
                res[name].append("ok")
                delivered.update(keys)
            elif name == "toast":
                ok, d = send_toast(title, lines, ch["toast"].get("app_id", TOAST_APP_ID)); res[name].append("ok" if ok else f"failed ({d})")
            else:
                ok, d = send_telegram(title, lines, env); res[name].append("ok" if ok else f"failed ({d})")
    rep["channels"] = {n: (("ok" if all(x == "ok" for x in v) else ";".join(sorted(set(v)))) if v else ("off" if not on[n] else "n/a")) for n, v in res.items()}
    # the log channel is the record of delivery: mark sent once written, even if toast/telegram failed (no re-spam loops)
    for st in keep:
        if all(k in delivered for k in st['storyKeys']):
            for k in st["storyGroups"]:
                last[k] = st["session"]
    os.makedirs(os.path.dirname(sent_path), exist_ok=True)
    new_keys = list(dict.fromkeys([event_key(e) for e in pos_todo + todo if event_key(e) in delivered]
                                  + [a['key'] for a in new_keep if a['key'] in delivered]))
    json.dump(dict(sent=(sent + new_keys)[-SENT_KEEP:], last=last, seen=next_seen), open(sent_path, "w", encoding="utf-8"))
    out(f"notify {session}: {len(pos_todo)} position + {len(new_keep)} event + {len(keep)} cluster notification(s), "
        f"digest {'yes' if dg.get('enabled') else 'no'}, {len(dropped)} digest-only  " + json.dumps(rep["channels"]))
    return rep


def main(argv=None):
    try:  # the plain wording uses ₹; a cp1252 console in the nightly pipe must not crash the dry run
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001 - very old / redirected streams keep their encoding
        pass
    ap = argparse.ArgumentParser(description="Cluster Radar notifications")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--session")
    ap.add_argument("--config", default=CONFIG)
    a = ap.parse_args(argv)
    run(dry_run=a.dry_run, session=a.session, config_path=a.config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
