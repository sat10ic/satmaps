# SatMaps data feeds (W4a)

Run every feed as a script from `SatMaps/` (the interpreter here ignores the current directory for `-m`):
`python tools/feeds/<feed>.py [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--dry-run]`.
Outputs and `feed_registry.json` land in `design/data/feeds/`. Exit codes: 0 OK, 2 PARTIAL, 1 FAILED, 3 BLOCKED.
`python tools/feeds/check_feeds.py` names every stale or failed feed (exit 1); the manual earningspulse feed only warns.
`refresh_all.py` runs the feeds before the builders (steps marked `# W4a`); a failed feed never stops the refresh.

| Feed | Script | Output |
|---|---|---|
| NSE bulk + block deals | `deals.py` (+ `client_map.json`, edit it to reclassify names) | `deals.jsonl` |
| Announcements + board meetings | `announcements.py` | `announcements.jsonl` |
| Results from NSE, merged with Earnings Pulse | `results_nse.py` | `ep_earnings_merged.jsonl` |
| SEBI PIT insider disclosures | `insider.py` | `insider.jsonl` |
| F&O OI + basis, 60 sessions | `fo_oi.py` | `fo_oi.jsonl` |
| IPO identity candidate, then promote | `ipo_identity.py`, `promote_ipo_identity.py` | `ipo_in_year_candidate.csv` -> live `design/data/ipo_in_year_2026-09-23.csv` |
| Earnings Pulse snapshot import | `earnings_restore.py` | `ep_earnings_new.jsonl` |

## Earnings Pulse: manual export (the owner does this in his own browser)

earningspulse.ai sits behind a Vercel Security Checkpoint: scripts get HTTP 429, so there is no unattended export and none is attempted.
Results **dates and timing** now come from NSE announcements (`results_nse.py`). Only the **quality label**, the growth fields and the
post-earnings fields need this export. Without it the freshness strip shows "Earnings pulse (quality labels: manual export needed)" as a warning.

1. In Chrome open `https://earningspulse.ai/earnings` and wait until the calendar has loaded (no login is needed). That is the current month.
   For the previous month press the left arrow (`https://earningspulse.ai/earnings?week=-6`). Do September too: it holds the Sep 12-30 filings the old file lacks (it showed 23 filings when inspected on 26 Oct).
2. Press F12, open the **Console** tab, paste the whole of `tools/feeds/ep_snapshot_snippet.js`, press Enter. The browser downloads
   `ep_page_<date>_week<view>.txt` (nothing is sent anywhere; it is the page's own inline data).
3. Put the file(s) into `SatMaps/design/data/feeds/_snapshots/` (create the folder if it is missing).
4. Import and merge:
   ```
   python tools/feeds/earnings_restore.py      # reads every ep_*.txt in _snapshots -> ep_earnings_new.jsonl
   python tools/feeds/results_nse.py           # re-merges: Earnings Pulse rows keep their quality labels over the NSE-derived rows
   python tools/feeds/check_feeds.py
   ```
   `refresh_all.py` does steps 4a and 4b itself on its next run, so dropping the files is enough.

Repeat after each results week (the labels are only as fresh as the last export). The old `tools/ingest_ep_earnings.py` cannot read the
current page (it drops every record that nests `dropTime`); `earnings_restore.py` replaces it for new exports and never touches
`design/data/ep_earnings.jsonl`.
