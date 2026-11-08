"""Open Chartforge for the Focus list. Do not call Pi when the chart has no bars.

SatMaps does not read Pi's auth file. This runner does not write the Focus list.
"""
import json, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); DATA = os.path.join(WEB, 'public', 'data')
OUT = os.path.join(DATA, 'chart_review.json')
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import write_json_atomic
DESK = os.environ.get('CHARTFORGE_URL', 'http://localhost:5178/')
PI = os.environ.get('SATMAPS_PI') or (r'C:\Users\satta\AppData\Roaming\npm\pi.cmd' if os.name == 'nt' else 'pi')
MODEL = os.environ.get('SATMAPS_PI_MODEL') or 'xai/grok-4.7'

def gate(text, has_chart=False):
    t = text or ''
    if 'Waiting for price data' in t or 'Failed to fetch' in t: return 'no-bars'
    return 'bars' if has_chart else 'no-bars'

def clamp(note, allowed):
    if not isinstance(note, str): return None
    text = ' '.join(note.split())
    if not text or '₹' in text or text == 'No new nuance.': return None
    if re.search(r"\b(I will|I'll|I shall)\b", text): return None
    words = set(re.findall(r'\b[A-Z]{2,}\b', text))
    if words - {s.upper() for s in allowed}: return None
    if len(text) > 240: text = text[:240].rsplit(' ', 1)[0]
    return text

def _live():
    """Read the drawn desk, not the HTML shell. Returns (text, has_chart) or None if the desk is down."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
            pg = b.new_page(viewport={'width': 1280, 'height': 665})
            pg.goto(DESK, wait_until='domcontentloaded', timeout=8000)
            pg.wait_for_timeout(1500)
            text = pg.locator('body').inner_text(timeout=4000)
            has_chart = pg.locator('canvas, svg').count() > 0 and 'Waiting for price data' not in text
            b.close()
            return text, has_chart
        except Exception:
            return None

PROMPT = (
    "Answer now. Do not say that you will read the chart. "
    "The image is only the daily price pane. Ignore any side panel. "
    "Use only that pane. Do not invent a name, a price, a stop, or a target. Do not write a rupee price. "
    "Write two short sentences about the last bars: rising, falling, wide, or tight. "
    "Or write: No new nuance. This is not an order."
)

def ask(image, symbol):
    # @path must be its own argument. Pi resolves it from the working directory.
    return subprocess.run(
        [PI, '--print', '--no-session', '--model', MODEL, '--exclude-tools', '*', '@' + os.path.basename(image), f'The symbol is {symbol}. {PROMPT}'],
        cwd=os.path.dirname(os.path.abspath(image)),
        capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=200)

def review(symbols):
    from playwright.sync_api import sync_playwright
    shots = os.path.join(WEB, 'audit_20261010', 'setups', 'align', 'after', 'cf')
    os.makedirs(shots, exist_ok=True)
    notes = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        pg.goto(DESK, wait_until='domcontentloaded', timeout=15000)
        pg.wait_for_timeout(2000)
        text = pg.locator('body').inner_text(timeout=4000)
        if gate(text, has_chart=pg.locator('canvas').count() > 0) != 'bars':
            b.close()
            return 'no-bars', notes
        box = pg.locator('input[placeholder="Company or ticker"]')
        for s in symbols:
            box.fill(s)
            opt = pg.locator('.cf-stock-search-results [role="option"]').filter(has_text=s).first
            opt.wait_for(timeout=8000)
            opt.click()
            pg.wait_for_timeout(1500)
            shot = os.path.join(shots, s + '.png')
            pane = pg.locator('[data-testid="chart-host"]')
            pane.screenshot(path=shot)
            print('shot', s, flush=True)
            try:
                got = ask(shot.replace('\\', '/'), s)
            except Exception as e:
                print('pi failed', s, e, flush=True)
                continue
            note = clamp((got.stdout or '').strip(), {s})
            if note: notes[s] = note
            print('note', s, bool(note), flush=True)
        b.close()
    return 'bars', notes

def main():
    S = json.load(open(os.path.join(DATA, 'setups.json'), encoding='utf-8'))
    symbols = list(S.get('shortlist') or [])
    try:
        status, notes = review(symbols)
    except Exception as e:
        write_json_atomic(OUT, dict(status='desk-down', symbols=symbols, notes={}, error=str(e)[:200]), indent=1)
        print('desk-down', e); return 0
    write_json_atomic(OUT, dict(status=status, symbols=symbols, notes=notes, model=MODEL if status == 'bars' else None),
                      indent=1)
    print(status, len(notes), 'notes')
    return 0

if __name__ == '__main__':
    sys.exit(main())
