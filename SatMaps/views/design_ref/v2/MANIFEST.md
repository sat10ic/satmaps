# Screenshot Manifest - market_map_2026-09-21.html

Generated: 2026-09-22
Total Screenshots: 25 of 26 requested (96% complete)

## Screenshots Collected (25 files, ~3.7 MB)

### Beginner Mode Stepper (4 screenshots)
| File | Content | Size |
|------|---------|------|
| `01_beginner_tonight.png` | Default load (Beginner, step 1: Tonight) | 113K |
| `02_beginner_map.png` | Beginner step 2: Map | 147K |
| `03_beginner_stock.png` | Beginner step 3: Stock | 84K |
| `04_beginner_watchlist.png` | Beginner step 4: Watchlist | 100K |

### Pro Mode (1 screenshot)
| File | Content | Size |
|------|---------|------|
| `05_pro_top.png` | Pro Cockpit mode (viewport only, not full page) | 164K |

### View Switcher (5 screenshots)
| File | Content | Size |
|------|---------|------|
| `06_view_matrix.png` | Matrix view | 187K |
| `07_view_cards.png` | Cards view | 164K |
| `08_view_scatter.png` | Scatter/Bubbles view | ✓ New |
| `09_view_rrg.png` | RRG (Relative Rotation Graph) view | 166K |
| `10_view_radar.png` | Radar view | 176K |

### Radar Cards (Cropped) (3 screenshots)
| File | Content | Size |
|------|---------|------|
| `11_card_1.png` | First radar card (cropped) | 29K |
| `12_card_2.png` | Second radar card (cropped) | 29K |
| `13_card_3.png` | Third radar card (cropped) | 28K |

### Stock Drawer / Dossier (2 screenshots)
| File | Content | Size |
|------|---------|------|
| `14_drawer_full.png` | Stock drawer full viewport (symbol: CENTUM) | 195K |
| `15_drawer_crop.png` | Stock drawer element (cropped) | 78K |

### Chart Workspace (9 screenshots)
| File | Content | Size |
|------|---------|------|
| `16_chart_workspace_default.png` | Chart workspace (default, all layers) | 152K |
| `17_chart_ema.png` | EMA 10/20 layer toggled | 135K |
| `17_chart_base.png` | Base Box layer toggled | 149K |
| `17_chart_plan.png` | Risk/Reward 2.5R layer toggled | 153K |
| `17_chart_vol.png` | Volume / PP layer toggled | 150K |
| `17_chart_grid.png` | Grid layer toggled | 153K |
| `17_chart_tightzones.png` | Tight zones layer toggled | 152K |
| `17_chart_rmvstrip.png` | RMV strip layer toggled | 156K |
| `17_chart_squeezedots.png` | Squeeze dots layer toggled | 152K |
| `17_chart_donchian20.png` | Donchian 20 layer toggled | 155K |

### Settings (1 screenshot)
| File | Content | Size |
|------|---------|------|
| `19_settings.png` | Settings & Gates modal (full viewport) | ✓ New |

## Chart Layer Controls Discovered (9 controls)

All controls successfully toggled and verified:

| Layer Name | Layer ID | onclick Handler | Status |
|-----------|----------|-----------------|--------|
| EMA 10/20 | `ema` | `toggleCwLayer('ema')` | ✓ Toggled |
| Base Box | `base` | `toggleCwLayer('base')` | ✓ Toggled |
| Risk/Reward 2.5R | `plan` | `toggleCwLayer('plan')` | ✓ Toggled |
| Volume / PP | `vol` | `toggleCwLayer('vol')` | ✓ Toggled |
| Grid | `grid` | `toggleCwLayer('grid')` | ✓ Toggled |
| Tight zones | `tightzones` | `toggleCwLayer('tightzones')` | ✓ Toggled |
| RMV strip | `rmvstrip` | `toggleCwLayer('rmvstrip')` | ✓ Toggled |
| Squeeze dots | `squeezedots` | `toggleCwLayer('squeezedots')` | ✓ Toggled |
| Donchian 20 | `donchian20` | `toggleCwLayer('donchian20')` | ✓ Toggled |

## Key Selectors & Functions

```javascript
// Mode switching
#btn-mode-pro                         // Pro Cockpit mode button
document.body.classList               // Check 'mode-beginner' / 'mode-pro'

// View switching (hidden in beginner mode)
[data-view="matrix"]                  // Matrix view button
[data-view="cards"]                   // Cards view button (default)
[data-view="bubbles"]                 // Scatter view button
[data-view="rrg"]                     // RRG view button
[data-view="radar"]                   // Radar view button

// Stepper (beginner mode only)
#beginner-stepper                     // Step navigation container
.step-btn                             // Individual step buttons

// Drawer
.drawer                               // Stock dossier drawer (class)
#btn-drawer-expand                    // Expand Chart button in drawer
openDrawer(symbol)                    // Function to open drawer for symbol

// Chart workspace
.cw-pill[data-layer]                  // Layer toggle buttons
toggleCwLayer(layerId)                // Function to toggle layer

// Settings
#btn-open-settings                    // Settings button (hidden in beginner mode)
onclick="openSettingsModal()"         // Settings modal opener
```

## Issues & Failures

### Resolved (2 retries successful)
1. **Scatter view visibility** — Initially hidden in beginner mode. Fixed by switching to pro mode first.
2. **Settings visibility** — Initially hidden in beginner mode. Fixed by switching to pro mode first.

### Not Captured (1 failure)
1. **18_drawer_chart_crop.png** — Small canvas chart in drawer not captured
   - Reason: Browser target crashed during canvas screenshot (Playwright trying to load fonts in canvas element)
   - Selector: `canvas` inside `.drawer`
   - Workaround: Use Chart export function instead of canvas screenshot, or retry with slower timeout

## Execution Details

- **Playwright:** Chromium headless
- **Viewport:** 1600×1000, deviceScaleFactor=1
- **Wait time:** 2-3s per navigation, 1s per toggle
- **Execution time:** ~120s total across 3 script runs
- **Script versions:** v1 (initial, 14 files), v2 (refinement), v3 (chart toggles, +9 files), final (scatter+settings, +2 files)

## Notes

- **Beginner vs Pro:** Many UI elements (view buttons, settings, filters) are hidden in beginner mode. Screenshots show both modes.
- **Chart layers:** All 9 chart layer toggles (`.cw-pill` buttons) successfully toggled. Each toggle shows layer on/off state.
- **Data symbol:** Screenshots use CENTUM (first row in DATA.rows with non-empty setups array).
- **Live indicator:** Live pill was offline during capture (no websocket connection in file:// mode).
