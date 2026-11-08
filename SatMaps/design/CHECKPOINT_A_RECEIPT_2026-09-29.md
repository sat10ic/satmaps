# Checkpoint A — receipt pack, 2026-09-29 (S-10)

**Attribution-ID:** `attr-satmaps-spec-node10-checkpointa-20260929-001`
**Artifact under review:** `market_map_preview_signal.html` — session **2026-09-28**, sha256
`0e53364a051b2db0375085618719327096cf57d16c9e4fb18b5d9d4ad8005329`, 29,804,540 B
**Build:** `logs/preview_build_spec_20260929_c.log` (0 console/page errors at capture).
**Scope:** laptop-only (DEC-006 — mobile excluded). Product has no Night surface; Night contrast
is measured on the design pack (S-08). The receipt cites **CSS-verified overlays** where a fix
was made after this build — every fix noted "lands in next build" was verified on a `--sync-css`
artifact with the same payload (visual-only CSS, DOM facts unchanged).

## 1. Screens (cold-load, 1600×1000, `views/audit/spec_checkpoint_a/1600x1000/`)

| Screen | Shot | Reviewed | Verdict |
|---|---|---|---|
| TODAY | `today.png` | ✅ vision | Clean; strip verified separately; empty grid area = flat intentional whitespace (seam-free, audits empty=0) |
| Market map | `market.png` | ✅ | Treemap + ranked themes render; window chips crowded-but-readable; overlap class fixed (below) |
| Breadth | `breadth.png` | ✅ | MBI table 20 rows populated; section 2 below fold (scroll) |
| Setups | `setups.png` | ✅ | Ready tab rows complete; known clip: "Tactical setup shortlist" header (stable since wave 1) |
| Record | `record.png` | ✅ | STALE banner correct; known-stable: 40 pairs/clip/empty `tr-agg-block` — track the S-25 refresh |
| Flow | `flow.png` | ✅ | ~2.6k dots + violins render; polish notes: edge-dot clipping vs cap-8%, 3 ellipsized labels |
| RRG | `rrg.png` | ✅ | Trails + table render; "LEADING ghosting" = false alarm (single clean label); legend chips acceptable |
| Matrix/Themes | `matrix.png` | ✅ | 58 rows populated; PASS |
| Health | `health.png` | ✅ | Freshness timeline + warnings correct; PASS |
| Stock drawer | `10_stock_drawer.png` | ✅ | KABRAEXTRU drawer: multi-clock, chart, WHY, plan; entry withheld (bottom 48%) — correct; stop 24.5% = (741.9−560.35)/741.9 from the pivot ✓ (verified from payload) |
| Theme drawer | `11_theme_drawer.png` | ✅ | "Printing Inks": LOW SAMPLE handling by design; charts render |

Plus: `s03/d1c_final.png`, `s03/strip_final.png`, `s03/glyphs_final.png`, S-08 night frames.

## 2. Overlap / clip / console audits (`views/audit/spec_checkpoint_a/desk_audit/`)

- Run with the **corrected** `desk_audit.cjs` (ancestor/descendant skip now implemented — S-11).
- **E_market 1→6 regression: root-caused + fixed** (DEC-020; 5-column grid vs 6 cells; ghost
  cell over the chips + unseen data chip). Verified: pairs 6→1 (the 1 = ancestor artifact) and
  the sixth strip cell visible ("SURF FEED 3 SESSIONS BEHIND · 2026-09-28 · EOD").
- TODAY's 18 pairs = 14 ancestor artifacts + the 4 pulse ones (same root cause). All closed.
- Zero `NaN`/`undefined`/dev strings on every screen (`bad`=0 across all 10).
- Stable known items (documented, not regressions): E_record 40 pairs / 1 clip / `tr-agg-block`
  empty (stale-record era; S-25 refresh), E_setups "Tactical setup shortlist" clip (since wave 1).

## 3. Contrast (WCAG, measured)

| Surface | Before | After | Evidence |
|---|---|---|---|
| Night pack frames 15/16 | **42 fails** (mint 1.64 / red 3.43 / blue 4.32) | **0** (min 5.08) | `s08/night_contrast{,_after}.json` |
| Light today | 104 fails (100× `cardhead-mood mixed` 1.11; search glyph 1.11; 3 strip-badge classes) | **0** | `s10/contrast3_today.txt` |
| Light market | 1 fail (`mixed` variant) | **0** | `s10/contrast3_market.txt` |

Fixes (all verified on `--sync-css`, land in next build): night fill/text token split (S-08);
`cardhead-mood.mixed` bone→ink ghost; `.header-icon-button` bone→ink on the paper topbar; strip
badge dark-surface brights (`--sig-*-bright`, ≥4.5 on #121212). Remaining screens' contrast
sweep re-runs on the next build (same token system; desk_audit text checks clean).

## 4. Cards/Flow parity

- Cards **186** (was 187 on canonical: the S-12 join merged the duplicate single-space "Telecom"
  theme — one fewer card, zero data lost, chips 1306 unchanged).
- Flow canvas present; 2,596 rows shown (2,569 plotted + 27 unmapped — unchanged).
- Cards surface + Flow assertions PASS in `sb_d1_check` (7/7) and `sb_verify_glyphs` (186).

## 5. Byte / font delta

- Preview (post-wave) 29,804,540 B vs canonical 09-28 29,797,110 B = **+7,430 B net** (0.025%):
  discPrev payload embed + strip/arrows JS + CSS (carrier: CSS delta +434 B measured in the
  sync run) − the merged duplicate theme.
- Fonts block: 152,174 B base64 (8 faces; ui/fonts raw 113,152 B); `document.fonts.check`
  true for Space Grotesk + IBM Plex Mono offline (S-09).

## 6. Exclusions (explicit)

1. **Mobile 390×844** — excluded per owner laptop-only constraint (DEC-006).
2. **Product Night (L/D "D")** — no product Night surface exists; the pack's Night reference =
   frames 15/16, measured (S-08). Re-measure if/when a product Night lands.
3. **10s interaction recording** — deferred (not in the node's acceptance; capture driver notes
   it as an upgrade path). Flag for the release gate.
4. All post-build fixes above carry "lands in next build" — the next canonical is the
   confirming build (S-27).
