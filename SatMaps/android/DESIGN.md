---
name: SatMaps Live
description: A dark desk for one person, read at arm's length during the NSE session.
colors:
  night-paper: "#0E1114"
  desk-ink: "#E6E2D6"
  hairline: "#2A2E33"
  session-amber: "#C4A15A"
  up: "#8FCB9B"
  down: "#E07A70"
  fired: "#3D7EFF"
typography:
  title:
    fontFamily: "sans-serif"
    fontSize: "20sp"
    fontWeight: 400
  body:
    fontFamily: "sans-serif"
    fontSize: "16sp"
    fontWeight: 400
  label:
    fontFamily: "sans-serif"
    fontSize: "14sp"
    fontWeight: 400
  price:
    fontFamily: "monospace"
    fontSize: "22sp"
    fontWeight: 400
rounded:
  sm: "2px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
components:
  button-primary:
    backgroundColor: "{colors.desk-ink}"
    textColor: "{colors.night-paper}"
    rounded: "{rounded.sm}"
    height: "48px"
  tab:
    textColor: "{colors.desk-ink}"
    rounded: "{rounded.sm}"
    height: "48px"
  banner-stale:
    backgroundColor: "{colors.session-amber}"
    textColor: "{colors.night-paper}"
    padding: "6px 12px"
---

# Design System: SatMaps Live

## Overview

**Creative North Star: "The night desk"**

The tablet stays on a desk from the open to the close. The screen is dark so it can sit in the room. Type is large enough to read without leaning in. The only color that means "act" is the fired accent, and it appears on a triggered plan and nowhere else.

This file describes the Android desk in `android/`. It does not describe the SatMaps research site on the PC.

**Key Characteristics:**

- One dark appearance. There is no light theme.
- Flat surfaces. Depth is a 1 dp hairline, not a shadow.
- Prices are monospace. Everything else is the system sans.
- The desk opens onto the plans. There is no sign-in screen.

## Colors

The palette is a night surface, an ink, a hairline, and three signals.

### Primary

- **Fired** (`colors.fired`): the 2 dp bar on a plan whose lifecycle is TRIGGERED. It is not a button color.

### Neutral

- **Night paper** (`colors.night-paper`): the desk background.
- **Desk ink** (`colors.desk-ink`): text, the Import label, and the filled primary button when one exists.
- **Hairline** (`colors.hairline`): rules, tile borders, and the unselected plan bar.

### Named Rules

**The One Voice Rule.** Fired blue is the only accent. Up green and down red are numbers, not decoration. Amber is only the stale-plan banner.

## Typography

**Body font:** the Android system sans.
**Price font:** the Android monospace face.

**Character:** Quiet, large, and tabular where the figure is a price.

### Hierarchy

- **Title** (20sp): the regime line on Pulse.
- **Body** (16sp): phase, feed, plan rows.
- **Label** (14sp): index names. Maturity is 12sp and still ink, not a faint gray.
- **Price** (22sp monospace): last prices on the index tiles.

**The Arm's Length Rule.** Do not drop body type below 16sp. 12sp is reserved for the maturity line.

## Layout

The Pad is landscape. Below 840 dp of width the four index tiles become a two-by-two grid. At 840 dp and above they sit in one row. Plans scroll as a lazy list. The header is phase, feed, then Import. Tabs are Pulse and Plans, each at least 48 dp tall.

## Elevation & Depth

Flat. No shadows. A selected tab is a 2 dp ink rule along its bottom edge. A triggered plan is a 2 dp fired rule along its left edge.

**The Flat-By-Default Rule.** Surfaces do not lift. State is a line, not a shadow.

## Shapes

Corners are 2 px. Borders are 1 dp hairline.

## Components

### Buttons

- **Shape:** square corners with a 2 px radius.
- **Import:** text button, ink on night paper, at least 48 dp tall.
- **Tabs:** the visible word is the name. Selected state is the bottom rule. Hit area is at least 48 by 48 dp.

### Cards / Containers

Index tiles are not cards. They are a hairline box with a name and a price. Internal padding is 8 dp.

### Navigation

Two text tabs under the header. No bottom bar. No sign-in step in front of them.

## Do's and Don'ts

### Do:

- **Do** read color from `DeskInk` in `android/app/src/main/java/app/satmaps/live/ui/DeskInk.kt`.
- **Do** keep Fired for TRIGGERED only.
- **Do** say the session in words: "Before the open", "Open", "Auction close", "Session over", "Market closed".

### Don't:

- **Don't** put a login wall in front of the desk.
- **Don't** add a second accent.
- **Don't** use gray for text that the owner must read.


Attribution-ID: attr-satmaps-live-nologin-20261101-001
