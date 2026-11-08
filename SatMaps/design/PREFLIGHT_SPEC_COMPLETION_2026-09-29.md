# PREFLIGHT — SatMaps V1 spec-completion program (G0)

**Written:** 2026-09-29 02:22 IST · **Node:** S-01 of `design/build_graph_spec_v1.json`
**Attribution-ID:** `attr-satmaps-spec-preflight-20260929-001`
**Contract:** `design/SPEC_LOOP_CONTRACT_2026-09-29.md` · **Authority:** `design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md`

All values below are **recomputed by the executor at 2026-09-29 ~02:20 IST**, not inherited from
a handoff. Where a recomputed value disagrees with the docs, the disagreement is stated.

## 1. Artifacts (sha256 recomputed, lowercase hex)

| File | Bytes | mtime (IST) | SHA256 (recomputed) | Matches doc? |
|---|---|---|---|---|
| `market_map_2026-09-28.html` (canonical) | 29,797,110 | 2026-09-29 01:29:50 | `7c8bf6fe…972d` (7C8BF6FED573C63A528287F4A73E5D4E71DE9ACD09766B7EFCCFA2003789972D) | **YES** — spec §13.7 / handoff §22.6 |
| `market_map_preview_signal.html` (preview) | 29,745,045 | 2026-09-28 10:22:58 | `3217ce10…a5fa` (3217CE103EFDF14DB2C83F6AB78A1BD465748014A5400B9F15C1C7C09AF1A5FA) | **YES** — spec §13.6 / handoff §21 |
| `market_map_2026-09-25.html` (previous canonical, diff source for S-05) | 29,013,373 | 2026-09-27 04:10:26 | `dd7e6cde…f89c` | n/a — captured for S-05 |

## 2. Writers / concurrency

- No `python.exe` or `node.exe` process at 02:17–02:22 IST whose command line references
  `satmaps|build_theme|desk_audit|sb_verify|probe`. **Tree is clear for a writer.**
- `Grok Bot.exe`, `Hermes.exe`, `codex-windows-sandbox-service` present as UI/service processes only.
- Rule in force: one writer per build; re-check immediately before every build.

## 3. Toolchain

| Item | Finding |
|---|---|
| Python (documented path `…\Programs\Python\Python314\python.exe`) | **reports Python 3.12.10** — docs call it "Python 3.14"; the label is wrong or cosmetic, the interpreter is what every recent build used. `pandas 3.0.1`, `pyarrow 25.0.1` import OK. |
| Node | v24.11.0 |
| Playwright | 1.62.1 at `koreanguy/unidesk_terminal/node_modules/playwright`; `require` verified by execution. Probe pattern: `NODE_PATH=/c/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules node tools/<probe>.cjs …` |
| Probe tools present | `sb_verify_glyphs.cjs`, `sb_verify_chip_rail.cjs`, `sb_verify_strip.cjs`, `desk_audit.cjs`, `sb_contrast.cjs`, `fetch_bhavcopy.py`, `sb_d1_check.cjs`, `sb_discovery_receipt.py`, `sb_g5_inventory.cjs` — all OK |
| Engine tools present | `lab_harness.py`, `build_edge_table_v2.py`, `build_gates_json.py`, `edge_table.py` — all OK |
| Payload cache | `.sb_cache/payload_extract.json` present (~30 MB, regenerate with `tools/sb_payload_extract.py`) |
| Disk | 33 GB free on C: — sufficient for builds + shots |

## 4. Data

- Newest bhavcopy: `sec_bhavdata_full_28092026.csv` (session 2026-09-28). 2026-09-29 file does NOT
  exist yet (expected ~18:00 IST) — S-27 is time-gated on this.
- Prior sessions present back through 2026-09-21 at least (full store is 2010–2026).

## 5. Git state (recorded, not fixed here)

- Branch `emergent`; last commit `d9903df7f` 2026-09-21. **1,275 uncommitted entries** — weeks of
  wave work is uncommitted. This program adds new files without touching others' dirty state;
  no commit/rewrite performed (destructive-action boundary).

## 6. Execution environment notes carried forward

1. PowerShell `cd` does not change .NET CWD — always pass absolute paths (handoff §2).
2. Build exit code may be 1 with warnings; judge by `written :` line + on-disk artifact.
3. `build_theme_matrix.py` reads `ui/js/*` and CSS at build start — edit BEFORE build, verify marker
   IN the artifact after (handoff §2.2).
4. The build is the only JS path. CSS-only changes can use the splice path (~40 s).
5. Cold-load probe with clean console is the only evidence for render-path changes (handoff §5).

## 7. Graph created this session

- `design/build_graph_spec_v1.json` (29 nodes S-01…S-29) + `design/BUILD_GRAPH_SPEC_V1.md` (synced board)
- `design/spec_loop.py` (pick/record/verify/brief/budget/sync) — `--pick` verified working (round 1/120)
- `design/SPEC_LOOP_CONTRACT_2026-09-29.md` — owner-role grant: owner-gated steps are adjudicated
  as owner + logged in `design/AUTONOMOUS_DECISIONS_2026-09-29.md`, never skipped, never waited on.
