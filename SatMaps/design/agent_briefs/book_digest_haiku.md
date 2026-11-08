BOOK DIGEST (Haiku) — turn one trading book into a rule ledger for SatMaps, a personal NSE (India) swing + intraday edge engine.

## Extract the text first (do not read the binary)
Python: C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe. Run it with `-I`. Write your extraction script and the extracted text into YOUR scratch folder (given in your prompt), never next to the book and never inside the SatMaps repo.
- PDF: `pypdf.PdfReader(path)`; write each page's text to `<scratch>/pages/p####.txt` (UTF-8; replace undecodable characters).
- EPUB: it is a zip; read the `.xhtml/.html` files in spine order (parse `content.opf` for the spine), strip tags (regex or html.parser), write one `<scratch>/chapters/c##.txt` per file.
Then read the text in chunks (Read tool, ~300 lines at a time). Read every chapter's text; you may skim front matter, acknowledgements, index and bibliography.

## What to extract (only what a trading system can use)
For every **rule, definition, threshold, checklist item, setup, entry trigger, stop rule, exit/trail/sell rule, position sizing/pyramiding rule, market-regime/exposure rule, scan/screen, review routine, or quantitative claim**:
- the item in one line, in your words;
- where it is (chapter + page or chapter file);
- at most one supporting quote of ≤ 15 words (copyright: never more);
- **testable spec** if it is testable: signal at the close of day t (or on minute bars for intraday items), fillable entry (buy-stop above a level / limit with trade-through fill / next open), stop, exit, holding period;
- data needed: EOD bhavcopy (OHLCV, day VWAP `AVG_PRICE`, delivery qty, trade count) / minute bars / ownership or flow data / fundamentals;
- India note if something obviously breaks on NSE (circuit limits, T2T/BE series, F&O ban, 375-minute session 09:15–15:30, STT costs, no cash-market overnight shorting);
- SatMaps status: compare with what exists — VCP (build_leaders.py), high tight flag, squeeze, MA 10/20 pullback, undercut-and-rally, EP/dEP (results-day gap and delayed EP), IPO windows, washout RSI2 limit-buy, presence/footprint (delivery z, ticket z, late-session lift, close position), regime engine (FLUSH/STRIKE/RECOVERY/NORMAL), theme follow-through, J Law confluence/support stack. Mark EXISTING / VARIANT / NEW.

Skip motivational material unless it is an operational rule (e.g. "cut size after 3 losses" IS a rule).

## Output
Write `C:\Users\satta\Downloads\koreanguy\SatMaps\design\research\books\<slug>.md` (create folders) with:
1. One paragraph: what the book is, author, year, market, style (≤ 80 words).
2. The rule ledger table (columns: # | item | location | quote ≤15w | testable spec | data | India note | SatMaps status).
3. "Top 10 for SatMaps": the ten items most worth testing or building, one line each, why.
4. Gaps / things you could not read.
Markers: Certain (stated in the book) / Likely (your inference) / Unverified. Never invent page numbers, quotes or performance figures.

Final reply ≤ 150 words: number of items, the top 5 for SatMaps, anything unreadable. No edits anywhere except your scratch folder and the one output file. No git. No .env.
