#!/usr/bin/env python
"""Embed real SatMaps data into design/prototype/viz_concepts.html (viz concept gallery).

Reads (read-only) from web/public/data/: today_slice.json, setups.json, cluster_radar.json,
presence.json, decisions.json, monitor.json. Writes the JSON blob between the
<!--DATA:BEGIN--> ... <!--DATA:END--> markers of the HTML. Nothing is invented: a missing
field is emitted as null and the page prints "missing".

Usage: python tools/build_viz_concepts.py
"""
import json, os, sys, time, hashlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "web", "public", "data")
HTML = os.path.join(ROOT, "design", "prototype", "viz_concepts.html")
BEGIN, END = "<!--DATA:BEGIN-->", "<!--DATA:END-->"


def load(name, need=None, tries=6):
    """Read a JSON file; the nightly build rewrites these, so retry on a partial write."""
    p = os.path.join(DATA, name)
    last = None
    for _ in range(tries):
        try:
            with open(p, encoding="utf-8") as f:
                j = json.load(f)
            if need and not need(j):
                raise ValueError("shape check failed")
            return j
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(4)
    raise SystemExit(f"cannot read {name}: {last}")


def r(v, n=2):
    return None if v is None else round(v, n)


today = load("today_slice.json", lambda j: "up20" in j["groups"]["industry"][0])
setups = load("setups.json", lambda j: j.get("flowCohort"))
radar = load("cluster_radar.json")
presence = load("presence.json")
decisions = load("decisions.json")
monitor = load("monitor.json", lambda j: "hist" in j)

rows = {x["s"]: x for x in today["rows"]}

# ---- concept 1: industry groups + members --------------------------------------------------
groups = []
used = set()
for g in today["groups"]["industry"]:
    if "up20" not in g:
        continue
    w = g.get("win", {})
    groups.append({
        "name": g["name"], "sector": g.get("sector"), "n": g["count"], "state": g.get("state"),
        "vsMkt1M": g.get("vsMarket1M"),
        "med": [[d, v] for d, v in g["seq20"]],            # per-session median return %
        "up": [[d, u, n] for d, u, n in g["up20"]],         # per-session share of members up (%)
        "w1D": {k: w.get("1D", {}).get(k) for k in ("median", "upPct", "spread")},
        "w5D": {k: w.get("5D", {}).get(k) for k in ("median", "upPct", "spread")},
        "w1M": {k: w.get("1M", {}).get(k) for k in ("median", "upPct", "spread")},
        "members": g["members"],
    })
    used.update(g["members"])
members = {}
for s in used:
    x = rows.get(s)
    if not x:
        continue
    members[s] = {"seq": x.get("seq"), "r1": x["ret"].get("1D"), "r5": x["ret"].get("5D"),
                  "r1m": x["ret"].get("1M"), "rs": x.get("rs63Pctile"), "adtv": x.get("adtvCr"),
                  "ind": x.get("ind")}

# ---- concept 2: coil cohort ------------------------------------------------------------------
coil = [{"s": x["s"], "ind": x["ind"], "rmvTrue": x.get("rmvTrue"), "tight": x.get("tightState"),
         "prime": bool(x.get("primeCoil")), "rs": x.get("rsPct"), "rvol": x.get("rvol20"),
         "tier": x.get("tier"), "toPivot": x.get("distToPivotPct"), "theme": x.get("theme")}
        for x in setups["flowCohort"]]

# ---- concept 3: breadth river ---------------------------------------------------------------
h = monitor["hist"]
N = 60
breadth = {k: h[k][-N:] for k in ("d", "adv", "dec", "up4", "dn4", "a20", "a50", "a200", "nh", "nl")}
ch = monitor["chart"]
regime_by_day = dict(zip(ch["d"], ch["verdict"]))
breadth["verdict"] = [regime_by_day.get(d) for d in breadth["d"]]
v = monitor["verdict"]
regime = {"state": v.get("verdict"), "legacy": v.get("legacyVerdict"), "since": v.get("since"),
          "sessions": v.get("sessions"), "label": v.get("regimeLabel"),
          "daysSinceFlush": (v.get("regime") or {}).get("daysSinceFlush"),
          "lastFlush": (v.get("regime") or {}).get("lastFlush"),
          "breadthPct": v.get("breadthPct"), "inputs": v.get("inputs"),
          "statRow": {k: today["statRow"].get(k) for k in ("regime", "substate", "advances", "declines", "above50", "above20", "above200")}}
ind_hist = {k[4:]: {"score": g["score"], "rank": g["rank"]}
            for k, g in radar["history"]["groups"].items() if k.startswith("ind:")}
group_hist = {"dates": radar["history"]["dates"], "groups": ind_hist,
              "scoreFormula": radar["meta"].get("scoreFormula")}

# ---- concept 4: presence + decisions ---------------------------------------------------------
dec_by = {}
for d in decisions["rows"]:
    if d["lane"] == "PRESENCE":
        dec_by[d["subject"]] = d
pres = []
for p in presence["rows"]:
    d = dec_by.get(p["s"])
    pres.append({
        "s": p["s"], "ind": (rows.get(p["s"]) or {}).get("ind"), "tier": p["tier"], "score": p["score"], "rank": p["rank"],
        "foot": p.get("footprintClass"), "dir": p.get("direction"), "ret": p.get("retPct"), "adr": p.get("adrPct"),
        "exc": p.get("exceptionCount"), "mdv": p.get("mdvtCr"), "plain": p.get("plain"),
        "catalyst": (p.get("parts") or {}).get("catalystWindow"), "chips": p.get("chips"),
        "dims": p.get("dimensions"),
        "life": d and d["lifecycle_state"], "actionable": d and d["actionable"]["value"],
        "maturity": d and d["maturity"], "role": d and d["attention_role"],
        "entry": (p.get("entry") or {}).get("level"), "stop": (p.get("stop") or {}).get("level"),
    })
pres_meta = {"counts": {k: presence["counts"].get(k) for k in ("PRESENT", "IGNITED", "BUILDING", "NOISE", "negativeRows", "eligible", "universe")},
             "status": presence.get("status"), "presentRule": presence["params"].get("presentRule")}

blob = {
    "session": today["session"], "builtAt": (today.get("_meta") or {}).get("built_at"),
    "groups": groups, "members": members, "coil": coil, "coilAsOf": setups.get("flowCohortAsOf"),
    "breadth": breadth, "regime": regime, "groupHist": group_hist,
    "presence": pres, "presenceMeta": pres_meta,
    "decisionsRegime": decisions.get("regime"),
}
js = json.dumps(blob, separators=(",", ":"), ensure_ascii=False)

with open(HTML, encoding="utf-8") as f:
    src = f.read()
a, b = src.index(BEGIN), src.index(END)
out = src[: a + len(BEGIN)] + '<script id="viz-data" type="application/json">' + js.replace("</", "<\\/") + "</script>" + src[b:]
with open(HTML, "w", encoding="utf-8") as f:
    f.write(out)
print(f"embedded {len(js)/1024:.0f} KB | groups {len(groups)} members {len(members)} coil {len(coil)} "
      f"breadth {len(breadth['d'])}d presence {len(pres)} | session {today['session']} | sha {hashlib.sha1(js.encode()).hexdigest()[:8]}")
