I'll read the task brief and follow it exactly, staying inside this repo.The exit rules are too close to the market: breadth, follow-through, and leader failure need to be theme-specific, and only recently hot themes can roll over. I'll change those signals and the tests that lock the old behavior.Exit pressure now fires only for a theme that was hot in the last 20 sessions, and only when the theme is worse than the market.

`web/tools/theme_tells.py`: constants `105-114`; definition `145`; RRG move `484-510` (LEADING→WEAKENING, and LEADING or IMPROVING within 15 sessions; the 180–270° heading is stored and does not count); breadth versus the liquid universe `525-551` (20 points); follow-through versus the theme’s own 60-day rate `554-563`; leader versus the market median `566-592` (3 sessions, 1 ADR); hot-only gate and flush note `640-760`, `871`, `947`. New constants are marked `# PROVISIONAL - untested`. Tests: market-relative breadth `test_theme_tells.py:419`, eligibility `436`, never-hot RRG `365`, acceptance `781`.

Pytest: **40 passed, 0 failed**.

2026-10-23 is FLUSH. ROLLING_OVER is **15 of 98**, each hot. Every theme carries “market-wide flush: exits judged vs market”.

Sugar was NONE on 10-09, 10-12, 10-13, 10-14, and 10-15. EASING on 10-16 (RRG weakening). ROLLING_OVER on 10-19, 10-21, and 10-22.

Dairy from 09-01: EASING on 09-01–09-04, 09-07–09-09, 09-16, 09-18, 09-21, 09-29, 09-30, 10-07–10-09, 10-14, 10-16, 10-22, 10-23. ROLLING_OVER on 09-17, 10-19, and 10-21. NONE on 09-15, the §13 peak.

ROLLING_OVER on 2026-10-23: Aerospace & Defense, Civil Construction, Garments & Apparels, Lubricants, Other Agricultural Products, Other Textile Products, Paper & Paper Products, Personal Care, Plastic Products - Industrial, Specialty Chemicals, Stockbroking & Allied, Sugar, Agri & Rural Staples, Capital Markets, Ethanol & Distilleries.

Aerospace (follow-through 56% vs 57%) and Capital Markets (43% vs 45%) clear on a one- or two-point gap, because any drop versus the theme’s own rate counts.
