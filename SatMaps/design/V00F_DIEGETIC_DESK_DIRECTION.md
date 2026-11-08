# V00F direction — the diegetic desk (owner references, 2026-09-20)

Attribution-ID: attr-satmaps-v00f-diegetic-direction-20260920-083

Owner critique: the build "looks and feels like a skin of an RTS rather than a game itself."
Correct diagnosis: everything so far is a **dashboard wearing game labels** — a web page with
"Brief" and "Campaign map" painted on it. The four references the owner supplied are the
opposite: **diegetic interfaces**, where the UI is made of the game world's own physical
objects and the fiction is the interface, not a label on it.

## What the style is called

- **Diegetic UI** — the umbrella term: interface elements exist inside the world as objects
  (Papers, Please's desk of documents; Dead Space's in-suit health display).
- **Skeuomorphism** — the rendering technique: digital things drawn as real materials
  (paper, stamped ink, brass, dithered newsprint). Business Tycoon Online / Capitalism Lab
  are skeuomorphic *game-panel chrome* — ornate, but still panels. That is the reference
  class we do NOT want; it would be a richer skin of the same mistake.
- The Pope papers (Papers, Please, The Republia Times) specifically: the **paperwork /
  document-inspection sim** — drab institutional print, forms, stamps, 1-bit dithered
  newsprint, a desk as the play field. Sometimes called "bureaucracy-core".

## Why the references fit SatMaps almost exactly

Papers, Please's loop IS our loop: inspect a document → stamp a decision with a reason → the
consequence arrives next day → scarcity (family budget ≡ supply/heat). The Republia Times IS
our night: a day clock, a resolve-the-hand step, an End Day button. The trading desk's own
paperwork is barely fiction at all — order tickets, ledger, tape, telex, annual reports. So
the diegetic direction satisfies the institutional-desk contract's "minimal fictionalization"
better than any game chrome: **the desk is the game**.

## The mapping (existing components → physical objects; no logic changes)

| Component (V00C/V00B) | Diegetic object |
|---|---|
| Candidate roster row / unit card | **Index card in the rank file** — ruled paper, mono type, top tab |
| WATCH / ACT / SKIP decision | **Rubber stamp on the card** — teal WATCH, amber ACT, grey SKIP; SKIP carries the reason under the stamp |
| The Brief | **The telex / overnight dispatch sheet** — one paper on the desk, wire-service headline + the field report |
| Journal | **The ledger book** — append-only lines, one row per stamped decision |
| Dispatch letter | **The scout's filed report** (already voiced; becomes a printed sheet) |
| Campaign map | **A paper chart pinned to the desk** — pins = settlements, annotations = watchlist |
| Turn dial | **The date stamp / calendar dial** — turning it moves the desk to the next session |
| Supply / heat | **Desk counters** — slot tray and heat gauge as physical instruments |
| Radial menu / drag | Stamp pad + moving the card (secondary, as frozen) |

Palette: paper + stamp inks. The light base shipped in slice 1 is the paper; the semantic
status tokens (teal/amber/grey/red) are the stamp inks. No new hues.

## Hard lines

- Legibility beats distress: no fake coffee stains or heavy textures that cost contrast;
  every rendered pair stays ≥ 4.5 (the harness enforces it).
- Stamps are recording affordances, never rewards: identical weight for a pass and a play
  (anti-casino rule 6).
- Reduced motion: objects do not animate in (or out) — only settle opacity; the existing
  motion tokens already collapse to 0ms.
- One implementation per computation: the desk is CSS + the existing renderers; no second
  data path.

## Build order (V00F)

1. **Slice 3 (this slice): proof of feel** — roster row as index card, decision as rubber
   stamp. Judged by the owner on one screen before wider application.
2. Card file / ledger skin for Stack and Dispatch.
3. Telex sheet for the Brief; date-stamp turn dial.
4. Pinned-paper map pass; desk counters.
5. Freeze as the V00F style/screen/component contract (the gate's actual deliverable).

Attribution-ID: attr-satmaps-v00f-diegetic-direction-20260920-084
Slice 3a (owner call, same day): the command panel's `position: sticky; bottom: 0` is removed —
it floated over the roster permanently, could not be minimised, and blocked the view. It is now
a normal block at the end of the route; W/A/S stay global, so recording is unchanged. Verified:
141 checks green, states 8/8, desk_stamps.png recaptured.

Attribution-ID: attr-satmaps-v00f-diegetic-direction-20260920-090
**Slice 4 — APPROVED and applied.** The owner recorded the verdict in session 2026-09-20:
"style is ok...approved...go ahead now." The desk skin rolled out across the surfaces (pure
CSS over the existing renderers): Brief/Live-Watch as telex sheets (ruled, TELEX header),
Dispatch journal on ledger ruling, Campaign map as a pinned paper chart (brand pin dots,
paper ruling), turn label as a green date stamp, candidate index cards + decision stamps
(consolidated from the slice-3 proof). The developer fixture selector was hidden from the
product UI (class-display-beats-[hidden] trap re-fixed; the check now asserts computed
display:none). Verified: `checks: 142, failed: 0`, states 8/8, captures
`views/light_{decide,map,dossier,quadrant,dispatch}.png`. The desk counters (scarcity,
honesty badge) were already instruments from the light slice. What remains for the V00F gate
beyond this skin: the risk-matched whitebox loop spec and the screen-contract prose per route
(the contract skeleton is `V00F_STYLE_CONTRACT.md`).
