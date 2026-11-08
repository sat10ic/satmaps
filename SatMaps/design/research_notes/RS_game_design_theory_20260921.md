# RS: game-design theory + pixel tooling — banked for the career/practice layer

Status: SHELF-BANKED 2026-09-21 (content captured and mapped; nothing consumed inside the desk-v2 wave).
Landing spots: V24 career overlay (PARKED, owner activation), PRACTICE_VIEW / PRACTICE_PIT (apprenticeship loop), first raster pixel-art asset pass. Never gates desk-v2 acceptance.
Sources: (a) zhihu mirror of the Blizzard design-principles talk (source video: https://gdcvault.com/play/1028948/Applying-Blizzard-s-Core-Design; full captured text in hermes cache `zhuanlan.zhihu.com-bc93f760ff.md`); (b) zhihu mirror of Raph Koster "Game Design is Simple" (2025) — PARTIAL capture, see §2; (c) spritefusion-pixel-snapper README.

## 1. Blizzard's core design principles (verbatim list from the article's summary; Chinese kept, translation mine)

1. 实现幻想 — fulfil the fantasy
2. 让每个人都成为英雄 — let everyone be the hero
3. 易于上手，难于精通 — easy to learn, hard to master
4. 游戏性优先 — gameplay first
5. 让玩家按照自己的方式尽情游玩 — let players play their way
6. 集中精力 — concentrate / focus
7. 让玩家势不可挡 — make the player feel unstoppable
8. 进行奖励，而不是惩罚 — reward, don't punish
9. 控制为王。无限打磨优化控制系统 — control is king; polish the control system endlessly
10. 和朋友或敌人一起游戏，所有事情都会变更好 — play with friends or enemies; everything gets better
11. 无限的可玩性 — endless playability
12. 皮一下，找点乐子 — have some fun; land a wink

## Mapping to the desk — apply / translate / refuse (frozen hard lines win every conflict)

- 1 fantasy: already live — the fantasy IS the desk (EOD institutional paperwork). No change.
- 2 everyone a hero: already enforced — W/A/S stamps carry identical weight; SKIP is never second class.
- 3 easy/hard: this is the SPEC brief — a session reads in seconds; mastery = reading regime, coverage, vintages.
- 4 gameplay first: apply — the session path beats screen space. Findings F9/F15 were this principle being violated.
- 5 play their way: apply — optional selection ("Selecting a name is optional"), display-only search, no forced name.
- 6 focus: apply — one focal point per surface; F15 furniture diet.
- 7 unstoppable: REFUSE the power-fantasy reading (no P&L flattery, no score). Translate only as: the desk never hides behind ambiguity — a decision is always possible and always recorded.
- 8 reward not punish: translate — reward discipline (the W/A/S ritual, process rubric), never punish SKIP, no streak pressure. Matches the frozen gamify-discipline-never-P&L line.
- 9 control is king: apply hard — keyboard W/A/S, roving focus, focus return, 44px targets. The test suites already enforce this principle.
- 10 friends/enemies: parked — no social layer is planned; do not invent.
- 11 endless playability: translate to session cadence (one EOD session per day). REFUSE grind/urgency mechanics.
- 12 a wink: allow tiny off-critical-path easter eggs ONLY if the owner asks; not now.

Warning for future workers: principles 7 / 8 / 11 are the three that get misread into pressure mechanics. When in doubt the desk's frozen lines (no urgency, no confetti, no P&L) win.

## 2. Koster — "Game Design is Simple" (2025) — PARTIAL

The page fetch returned only the section skeleton plus one verbatim quote. Do NOT paraphrase Koster from the skeleton alone; re-capture in full via the browser when V24 or PRACTICE_VIEW work starts.

- Verbatim quote captured: "If you are trying to design and are thinking of a specific problem scenario you are not doing game systems design. You are doing level design. 'How to multiply numbers' is a problem. 'What is 6 x 9' is not a problem, it's content."
- Section skeleton seen: 六 变化与升级 (change & upgrades); 九 实际的系统设计 (practical systems design); 十二 简单，但并不简单 (simple, but not easy).
- Why it matters: the desk is a system that poses problems (session → decision); V24 would add progression across sessions. Koster's content-vs-system line is the same split as our declared-content doctrine.

## 3. Pixel Snapper — asset pipeline (trigger: first raster pixel-art pass)

- What: snaps AI-generated pixel art to a perfect grid and quantizes to a strict (optionally custom) palette. MIT, Rust, CLI + WASM + web UI.
- Why it exists (their README, paraphrased): current AI image models cannot hold a grid — pixel sizes drift, grid resolution drifts, colours leave the palette.
- CLI: `spritefusion-pixel-snapper sprites/batch_inputs sprites/batch_outputs --palette "0d2b45,203c56,544e68,8d697a"`
- WASM: `process_image(inputBytes, kColors?, pixelSizeOverride?, paletteHex?)`
- Our hook: pass the DESK PALETTE hexes (token layer) as the custom palette so generated sprites land on our grid and palette by construction. Piskel (online editor) for touch-ups; Pixelator for photo → pixel inputs.
- Trigger condition: only when the career/desk layer needs raster sprites. Nothing in the current desk-v2 wave uses raster assets (pixel type is CSS/canvas).
- Repo: https://github.com/Hugo-Dz/spritefusion-pixel-snapper (online: https://spritefusion.com/pixel-snapper)
