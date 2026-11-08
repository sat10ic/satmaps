# SatMaps v2.6, Explained in Full

*A complete plain-language companion to the SatMaps v2.6 Master Specification, for its owner. Written 8 November 2026.*

## How this book is built

The specification is long and dense. An earlier plain-language guide replaced its content with analogies, and that was rejected as too simple. This book does the opposite. **Every concept, rule, signal, setup, teacher, source book, quant method, state, sprint and screen in the specification appears here**, in the same order, under the same section number. Chapter 3 explains §3, Chapter 4 explains §4, and so on up to §15.

Plain language here means *explain*, never *remove*. Each concept gets up to five parts:

1. **What it is**, in everyday words.
2. **Why it is there**: the failure it prevents or the edge it finds.
3. **How SatMaps uses it**: which module or screen.
4. **In the spec's words**: the technical term and formula, kept short, so you can match this book back to the specification.
5. **Status**: one tag from the project ledgers (see below).

An analogy is sometimes added as one extra sentence. It is never the explanation.

## The idea that holds the whole document together

The specification's word for its main idea is **polymorphic** (many-shaped). In software, it means one interface that behaves differently depending on what it is handed. In SatMaps it means: **the same tool must behave differently depending on the market's mood and on the stock's character.** A rule that is good in a rising market can lose money in a panicky one. So SatMaps does not run one fixed checklist on everything.

This book uses three plain words for the market's mood. They are the author's own picture, from his §15, matched to the engine's labels:

| Plain word | Engine label | What the market feels like |
|---|---|---|
| **Sunny** | EXPANDING, persistent trend | Rising, stocks move on their own, breakouts follow through. |
| **Bumpy** | CHOPPY, transitional | Up and down, selective, many false starts. |
| **Stormy** | FLUSH, anti-persistent | Forced selling, everything falls together, bounces fail. |

Every chapter has a box named **How this chapter changes with the mood**, saying how its content behaves in sunny, bumpy and stormy markets and how it changes with the stock's character (a fresh leader, a new listing, a tired late-stage stock, a company nobody covers).

## Status tags

Each item carries one tag, taken from the project's own audit ledgers dated 8 November 2026 (`POLYDOC_V26_UI_LEDGER` and `POLYDOC_V26B_DELTA_LEDGER`). The ledger id is shown so you can look the row up.

| Tag | Meaning | Ledger verdict it comes from |
|---|---|---|
| **BUILT** | In the tool and visible, or the item is a policy/rationale that needs nothing to be built. | IN, IN (doc-only) |
| **PARTLY BUILT** | Some of it exists in the tool or on screen, not all. | PARTIAL |
| **PLANNED** | Not yet visible or on file. If the ledger has no row, this book also says PLANNED (unsure means PLANNED). | MISSING |
| **DROPPED** | Consciously skipped, with the reason given. | REJECTED |

Important limit: the ledgers judged what is **visible on the rebuilt screens and in the payload files**. An engine may compute something that no screen shows yet. In that case the ledger says MISSING and this book follows the ledger. The ledger itself marks some rows as *Unverified*; this book repeats that where it matters.

The final chapter (the status index) lists every tagged item with its ledger row, and counts them.

## Honest markers

This book uses four markers in the same way the project does:

- **Certain**: checked in the specification or a ledger.
- **Likely:** inferred, not checked.
- **Assumption: ... Tell me if wrong.**
- **Unverified:** I could not check it from the files I was given.

Numbers in the specification that are real rules (thresholds, caps, weights) are kept exactly. Numbers that are only samples (a VIX of 15.4, a stock called QUADFUTR with 584 shares) are marked **example** here, because the ledger says the author's sample values are illustrative.

## The two editions, and which is which

You supplied two files named "v2.6". They overlap but differ.

- **Edition 2** (62 KB) has long prose for §1–§7, then §12–§15. Its header claims "unabridged §1–§11", but §8–§11, the §6 roadmap detail and the §13 code are missing from that file.
- **Edition 1** (64 KB) has §1–§14 in a more compact style, including §8 (self-audit), §9 (flows), §10 (local AI computer), §11 (quant tier-list), the §6 five-sprint roadmap, and the §13 code.

Where both exist, this book explains both and says when they differ. Where the editions disagree, the owner's decisions of 8 November (COHERENCE_ADDENDUM) are applied and named.

## The specification's governing rule

Both editions open with the same mandate. It governs every chapter:

> History studies **rank** hypotheses. Only a **frozen, pre-09:15 IST forward paper test**, against matched random controls, with **Benjamini–Hochberg false-discovery control (q ≤ 0.10)**, is allowed to **promote** a lane. There are **no hard REJECTED gates**. Macro and flow readings are **conditioning axes**, and carry the banner *"Context, not a trigger."*

In plain words: old data may suggest an idea, but it cannot prove one. Only fresh, honestly recorded, pre-registered trading on paper can. And no single market signal is allowed to switch trading on or off by itself; it only colours how other evidence is read.

## Map: specification section to chapter

| Spec § | Chapter | Topic |
|---|---|---|
| 1 | 1 | Why fixed rule lists fail; the graded alternative |
| 2 | 2 | The four teachers as engine modules |
| 3 | 3 | Institutional presence and base freshness on NSE |
| 4 | 4 | Kalman, Hurst, PCA, GARCH, and non-ergodic sizing |
| 5 | 5 | The AI model and the operator's day |
| 6 | 6 | Engineering roadmap and the five sprints |
| 7 | 7 | The 655-rule inventory and the source books |
| 8 | 8 | Self-audit and microstructure overrides |
| 9 | 9 | FII/DII flows and Indian quant repositories |
| 10 | 10 | The local RTX 3060 computer |
| 11 | 11 | Quant model tier-list |
| 12 | 12 | Review reconciliation, 12 recovered rules, Reg 30 drift |
| 13 | 13 | Production modules (what each does) |
| 14 | 14 | Five-screen blueprint |
| 15 | 15 | The author's plain-English guide, expanded |
| — | 16 | Glossary |
| — | 17 | Status index |
