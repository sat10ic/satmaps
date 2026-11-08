# -*- coding: utf-8 -*-
"""Build the SatMaps v2.6 explainer: PNG figures, status index, EPUB 3, single HTML.
Run: python build_epub.py   (from anywhere). Needs: markdown, matplotlib, numpy."""
import os, re, sys, glob, html, base64, zipfile, uuid, datetime, collections
import xml.etree.ElementTree as ET
import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import figs

SRC = os.path.join(HERE, "src")
IMG = os.path.join(HERE, "images")
EPUB = os.path.join(HERE, "SatMaps_v2_6_Explained.epub")
HTMLF = os.path.join(HERE, "SatMaps_v2_6_Explained.html")
TITLE = "SatMaps v2.6, Explained in Full"

CSS = """
body{font-family:Georgia,'Times New Roman',serif;line-height:1.5;color:#000;background:#fff;margin:1em auto;max-width:46em;padding:0 1em}
h1{font-size:1.6em;border-bottom:2px solid #000;padding-bottom:.2em;margin-top:1.2em}
h2{font-size:1.3em;margin-top:1.6em}h3{font-size:1.1em;margin-top:1.3em}h4{font-size:1em}
blockquote{border-left:4px solid #000;margin:1em 0;padding:.2em 1em;background:#f2f2f2}
table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.85em}
th,td{border:1px solid #000;padding:.25em .45em;vertical-align:top;text-align:left}
th{background:#d9d9d9}
code{font-family:Consolas,monospace;font-size:.88em;background:#f2f2f2;padding:0 .15em}
div.fig{margin:1.2em 0;text-align:center;page-break-inside:avoid}
div.fig svg,div.fig img{max-width:100%;height:auto}
p.cap{font-size:.85em;font-style:italic;margin:.3em 0 0 0}
"""

TAGRE = re.compile(r"\b(PARTLY BUILT|BUILT|PLANNED|DROPPED)\b")
IDRE = re.compile(r"D-§\d+\.\d+|\bD\d{1,2}\b|\b\d{1,2}\.\d{2}\b")

# ------------------------------------------------------------------ status index
def parse_status(chapters):
    items = []  # (chapter_no, name, tag, ids)
    for fn, title, text in chapters:
        m = re.match(r"(\d+)_", os.path.basename(fn))
        chno = int(m.group(1)) if m else 0
        if chno in (0, 16, 17):
            continue
        heading = title
        for line in text.split("\n"):
            hm = re.match(r"^(#{1,4}) (.*)", line)
            if hm:
                heading = hm.group(2).strip()
                continue
            s = line.strip()
            if s.startswith("|") and s.count("|") >= 3:
                cells = [c.strip() for c in s.strip("|").split("|")]
                last = cells[-1]
                tm = re.match(r"^(PARTLY BUILT|BUILT|PLANNED|DROPPED)\b(.*)$", last)
                if tm:
                    ids = IDRE.findall(tm.group(2))
                    nm = re.sub(r"[*`]", "", cells[0])
                    items.append((chno, nm[:90], tm.group(1), ids))
                continue
            if "<!--S|" in s:
                for nm, tag, ids in re.findall(r"<!--S\|([^|]*)\|([^|]*)\|([^>]*?)-->", s):
                    items.append((chno, nm.strip()[:120], tag.strip(), IDRE.findall(ids)))
                continue
            if "**Status:**" in s:
                body = s.split("**Status:**", 1)[1]
                lead = None
                ls = re.sub(r"^([-*]|\d+\.)\s+", "", s)
                lm = re.match(r"^\*\*(.+?)\*\*", ls)
                if lm and not lm.group(1).startswith("Status"):
                    lead = lm.group(1)
                name = lead or heading
                # also bold lead appearing at the start of the line before Status when line begins with list marker
                tags = list(TAGRE.finditer(body))
                for i, t in enumerate(tags):
                    seg = body[t.end(): tags[i + 1].start() if i + 1 < len(tags) else len(body)]
                    pre = body[(tags[i - 1].end() if i else 0): t.start()]
                    pre = re.sub(r"[*`·]|ledger.*", "", pre).strip(" ,;.")
                    # ids only after 'ledger' or '·' marker in the segment
                    idseg = seg
                    k = seg.lower().find("ledger")
                    if k >= 0:
                        idseg = seg[k:]
                    elif "·" in seg:
                        idseg = seg.split("·", 1)[1]
                    else:
                        idseg = ""
                    ids = IDRE.findall(idseg)
                    nm = re.sub(r"[*`]", "", name)
                    if len(tags) > 1 and pre:
                        nm = nm + " — " + pre[:60]
                    items.append((chno, nm[:120], t.group(1), ids))
    return items


def build_status_md(items):
    cnt = collections.Counter(t for _, _, t, _ in items)
    tot = sum(cnt.values())
    out = ["# Status Index", "",
           "Every item tagged in Chapters 1 to 15, with its status and the ledger row(s) it comes from. "
           "Ledger ids: plain numbers like `2.15` come from `POLYDOC_V26_UI_LEDGER_2026-11-08.md`; `D-§` ids come from "
           "`POLYDOC_V26B_DELTA_LEDGER_2026-11-08.md`; `D1`..`D25` are the conflicts listed in the delta ledger's section D. "
           "A dash means the ledger has no row for that item (then it counts as PLANNED if not otherwise stated).", "",
           "## Counts", "", "| Status | Items |", "|---|---|"]
    for t in ("BUILT", "PARTLY BUILT", "PLANNED", "DROPPED"):
        out.append("| %s | %d |" % (t, cnt.get(t, 0)))
    out.append("| **Total tagged items** | **%d** |" % tot)
    out += ["", "(These count items in this book. Several ledger rows can map to one item and one ledger row to several, so the totals differ from the ledgers' own 198 + 252 row counts.)", ""]
    bych = collections.defaultdict(list)
    for it in items:
        bych[it[0]].append(it)
    for ch in sorted(bych):
        out += ["", "## Chapter %d" % ch, "", "| Item | Status | Ledger row |", "|---|---|---|"]
        for _, nm, tag, ids in bych[ch]:
            out.append("| %s | %s | %s |" % (nm.replace("|", "/"), tag, ", ".join(dict.fromkeys(ids)) or "—"))
    return "\n".join(out) + "\n", cnt


# ------------------------------------------------------------------ markdown to xhtml
FIGRE = re.compile(r"<p>\{\{(SVG|PNG):([^|}]+)\|(.*?)\}\}</p>", re.S)
_svg_counter = [0]
stats = {"svg": 0, "png": 0}
used_pngs = set()


def fig_html(kind, name, cap, png_prefix):
    cap = html.escape(cap.strip(), quote=False)
    if kind == "SVG":
        if name not in figs.SVG:
            raise SystemExit("missing svg " + name)
        svg = figs.SVG[name]()
        _svg_counter[0] += 1
        n = _svg_counter[0]
        svg = svg.replace('id="ah"', 'id="ah%d"' % n).replace("url(#ah)", "url(#ah%d)" % n)
        stats["svg"] += 1
        return '<div class="fig">%s<p class="cap">%s</p></div>' % (svg, cap)
    used_pngs.add(name)
    stats["png"] += 1
    return '<div class="fig"><img src="%s%s.png" alt="%s"/><p class="cap">%s</p></div>' % (png_prefix, name, cap[:140], cap)


def md_to_body(text, png_prefix):
    md = markdown.Markdown(extensions=["tables", "sane_lists", "toc"], output_format="xhtml")
    body = md.convert(text)
    body = FIGRE.sub(lambda m: fig_html(m.group(1), m.group(2), m.group(3), png_prefix), body)
    return body


def xhtml_page(title, body, css_href="style.css"):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">\n'
            '<head><meta charset="utf-8"/><title>%s</title><link rel="stylesheet" type="text/css" href="%s"/></head>\n'
            '<body>\n%s\n</body></html>\n' % (html.escape(title), css_href, body))


# ------------------------------------------------------------------ main
def main():
    os.makedirs(IMG, exist_ok=True)
    pngs = figs.make_pngs(IMG)
    files = sorted(glob.glob(os.path.join(SRC, "*.md")))
    files = [f for f in files if not os.path.basename(f).startswith("17_")]
    chapters = []
    for f in files:
        text = open(f, encoding="utf8").read()
        m = re.search(r"^# (.+)$", text, re.M)
        chapters.append((f, m.group(1).strip() if m else os.path.basename(f), text))
    items = parse_status(chapters)
    smd, cnt = build_status_md(items)
    sp = os.path.join(SRC, "17_status_index.md")
    open(sp, "w", encoding="utf8").write(smd)
    chapters.append((sp, "Status Index", smd))
    chapters.sort(key=lambda c: os.path.basename(c[0]))

    # chapter bodies
    pages = []
    for i, (f, title, text) in enumerate(chapters):
        _svg_counter[0] = 0 if False else _svg_counter[0]
        body = md_to_body(text, "images/")
        pages.append(("ch%02d.xhtml" % i, title, body))

    # validate well-formedness
    for fn, title, body in pages:
        ET.fromstring(xhtml_page(title, body).encode("utf8"))

    # ---------------- EPUB
    uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "satmaps-v26-explainer"))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = ['<item id="css" href="style.css" media-type="text/css"/>',
                '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>']
    spine = []
    for i, (fn, title, body) in enumerate(pages):
        props = ' properties="svg"' if "<svg" in body else ""
        manifest.append('<item id="c%02d" href="%s" media-type="application/xhtml+xml"%s/>' % (i, fn, props))
        spine.append('<itemref idref="c%02d"/>' % i)
    for p in sorted(used_pngs):
        manifest.append('<item id="img_%s" href="images/%s.png" media-type="image/png"/>' % (p, p))
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bid">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bid">%s</dc:identifier><dc:title>%s</dc:title>'
           '<dc:language>en</dc:language><dc:creator>SatMaps explainer</dc:creator><meta property="dcterms:modified">%s</meta></metadata>'
           '<manifest>%s</manifest><spine toc="ncx">%s</spine></package>' % (uid, html.escape(TITLE), now, "".join(manifest), "".join(spine)))
    nav_items = "".join('<li><a href="%s">%s</a></li>' % (fn, html.escape(t)) for fn, t, _ in pages)
    nav = xhtml_page("Contents", '<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>%s</ol></nav>' % nav_items)
    ncx = ('<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head>'
           '<meta name="dtb:uid" content="%s"/></head><docTitle><text>%s</text></docTitle><navMap>%s</navMap></ncx>' % (
               uid, html.escape(TITLE), "".join(
                   '<navPoint id="n%d" playOrder="%d"><navLabel><text>%s</text></navLabel><content src="%s"/></navPoint>' % (i, i + 1, html.escape(t), fn)
                   for i, (fn, t, _) in enumerate(pages))))
    container = ('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    if os.path.exists(EPUB):
        os.remove(EPUB)
    with zipfile.ZipFile(EPUB, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)
        for fn, title, body in pages:
            z.writestr("OEBPS/" + fn, xhtml_page(title, body), compress_type=zipfile.ZIP_DEFLATED)
        for p in sorted(used_pngs):
            z.write(os.path.join(IMG, p + ".png"), "OEBPS/images/%s.png" % p, compress_type=zipfile.ZIP_DEFLATED)

    # ---------------- single HTML (images embedded)
    parts = []
    for fn, title, body in pages:
        def emb(m):
            b = base64.b64encode(open(os.path.join(IMG, m.group(1) + ".png"), "rb").read()).decode()
            return 'src="data:image/png;base64,%s"' % b
        parts.append('<section>%s</section>' % re.sub(r'src="images/([^"]+)\.png"', emb, body))
    toc = "<ol>%s</ol>" % "".join('<li>%s</li>' % html.escape(t) for _, t, _ in pages)
    open(HTMLF, "w", encoding="utf8").write(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/><title>%s</title><style>%s</style></head><body>'
        '<h1 style="font-size:2em">%s</h1><h2>Contents</h2>%s%s</body></html>' % (html.escape(TITLE), CSS, html.escape(TITLE), toc, "".join(parts)))

    # ---------------- report
    total_words = 0
    print("Chapters:")
    for (f, title, text), (fn, _, body) in zip(chapters, pages):
        w = len(re.findall(r"\w+", text))
        total_words += w
        print("  %-22s %6d words %7d bytes  %s" % (os.path.basename(f), w, len(text.encode("utf8")), title[:60]))
    print("Total words", total_words, " md bytes", sum(len(c[2].encode("utf8")) for c in chapters))
    print("Figures: svg=%d png=%d total=%d" % (stats["svg"], stats["png"], stats["svg"] + stats["png"]))
    print("Status counts:", dict(cnt), "total", sum(cnt.values()))
    print("EPUB bytes", os.path.getsize(EPUB), " HTML bytes", os.path.getsize(HTMLF))
    validate()


def validate():
    with zipfile.ZipFile(EPUB) as z:
        assert z.testzip() is None, "zip corrupt"
        names = z.namelist()
        assert names[0] == "mimetype" and z.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        opf = ET.fromstring(z.read("OEBPS/content.opf"))
        ns = {"o": "http://www.idpf.org/2007/opf"}
        man = {i.get("id"): i.get("href") for i in opf.find("o:manifest", ns)}
        spine = [i.get("idref") for i in opf.find("o:spine", ns)]
        nav = z.read("OEBPS/nav.xhtml").decode("utf8")
        bad = 0
        for ref in spine:
            href = man[ref]
            assert "OEBPS/" + href in names, href
            if href not in nav:
                bad += 1
            doc = z.read("OEBPS/" + href)
            ET.fromstring(doc)
            for im in re.findall(rb'src="(images/[^"]+)"', doc):
                assert ("OEBPS/" + im.decode()) in names, im
        for h in man.values():
            assert "OEBPS/" + h in names, h
        print("VALIDATION OK: zip ok, mimetype first+stored, %d spine items all in manifest/nav (missing from nav: %d), all XHTML well-formed, all images present." % (len(spine), bad))


if __name__ == "__main__":
    main()
