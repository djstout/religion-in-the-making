#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *Religion in the Making* (Alfred North Whitehead; the Lowell Lectures, 1926;
Macmillan, New York, 1926).

    python3 scripts/build_epub.py      # writes build/Religion in the Making.epub

Sources, all made from free readings of the scan and settled on the scan itself:
  proofreading/text-final.md     the text, page by page (scripts/layout.py, notes.py, find_italics.py)
  proofreading/about.html        the note on the text

Markup of text-final.md, beyond paragraphs ("+ " carries a paragraph on from the page before) and *italic*:
  # Preface                         the Preface
  ## Chapter I: title               a chapter (a lecture)
  ### I. title                      a numbered section of a chapter
  {item} 1. text                    a numbered point, set in
  {quote} text, {qsource} (source)  a quotation set in, a paragraph to a block; its source, set to the right
  {signature} text                  the Preface's signature and date
  [^n], [^n]: text                  a footnote's mark and its text (numbered through the book)

Page numbers: the `<!-- Page N -->` markers are leaves of the scan; each printed page is its leaf less 4
(reconcile.printed_page), the front matter's roman pages too. There is no index.

What the edition adds: the Contents and the notes link to their places and back.
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import reconcile  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
TITLE = "Religion in the Making"
AUTHOR = "Alfred North Whitehead"
YEAR = "1926"
OUT = ROOT / "build" / f"{TITLE}.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/religion-in-the-making/1926"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/religion-in-the-making"
SCAN = "https://archive.org/details/religioninmaking00whit"

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
FRONT = {leaf: ROMAN[leaf - 5] for leaf in range(5, 15)}     # leaves 5-14: pp. i-x
FIRST, LAST = 15, 164                   # Chapter I's half-title (p. 11); the last page of text (p. 160)
DESCRIPTION = ("Whitehead's Lowell Lectures of 1926, four lectures on religion in history, religion and dogma, body "
               "and spirit, and truth and criticism: the doctrine of God that Process and Reality was to work out, set "
               "out here for the first time. The first edition (Macmillan, New York, 1926), rebuilt from a scan, "
               "keeping its page numbers and notes.")


def page_label(pdf):
    if pdf in FRONT:
        return FRONT[pdf]
    if FIRST <= pdf <= LAST:
        return str(reconcile.printed_page(pdf))
    return None


def roman_value(r):
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    return sum(-v[a] if i + 1 < len(r) and v[a] < v[r[i + 1]] else v[a] for i, a in enumerate(r))


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"
NBSP = "\u00a0"
NOTES = {}             # a footnote's number -> its text


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def small_caps(s):
    """Words the book sets in capitals as small capitals; not roman numerals."""
    def sc(m):
        w = m.group(0)
        if re.fullmatch(r"[IVXLC]+", w):
            return w
        return f'<span class="sc">{w[0] + w[1:].lower()}</span>'
    return re.sub(r"(?<![\w&;.])[A-Z][A-Z’]*[A-Z](?![\w’.])", sc, s)


def typeset(s, note_ref=None):
    """Escape, then italics (*...*), capitals, the notes' marks, page markers."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced emphasis: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = small_caps(s)
    if note_ref:
        s = re.sub(r"\[\^(\d+)\]", lambda m: note_ref(m.group(1)), s)
    if re.search(r"\[\^\d+\]|\{[a-z]", s):
        sys.exit(f"markup not understood: {s[:120]!r}")
    s = s.replace(". . . .", f".{NBSP}.{NBSP}.{NBSP}.").replace(". . .", f".{NBSP}.{NBSP}.")
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    return s


def plain(s):
    """A heading for the contents and the tab: no marks or asterisks."""
    return re.sub(PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s).replace("*", "")


# ---------------------------------------------------------------------------------------------------------------
# The text: sections and their blocks
# ---------------------------------------------------------------------------------------------------------------

class Section:
    def __init__(self, kind, first, title, file, kicker=None):
        self.kind, self.first, self.title, self.file, self.kicker = kind, first, title, file, kicker
        self.marks = ""
        self.blocks = []          # [kind, ...]


def load_pages():
    t = TEXT.read_text(encoding="utf-8")
    return {int(n): [x for x in b.split("\n") if x.strip()]
            for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}


def sections_from_text(pages, words):
    """The Preface (p. vii), then the four chapters. The Contents (ix-x) is made apart; a page with no text (a
    half-title, a blank) gives its marker to the next text."""
    secs = []
    sec = None
    pending = []                  # page labels not yet placed

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def new(s):
        nonlocal sec
        sec = s
        sec.marks = mark()
        secs.append(sec)

    def last_text_block():
        for b in reversed(sec.blocks):
            if b[0] in ("p", "item", "quote"):
                return b
            return None
        return None

    for pdf in [11, 12] + list(range(FIRST, LAST + 1)):
        pending.append(page_label(pdf))
        for line in pages.get(pdf, []):
            if line == "# Preface":
                new(Section("front", pdf, "Preface", "preface.xhtml"))
                continue
            m = re.match(r"## Chapter ([IVX]+): (.+)", line)
            if m:
                new(Section("chapter", pdf, m.group(2), f"chapter{roman_value(m.group(1)):02d}.xhtml",
                            f"Chapter {m.group(1)}"))
                continue
            m = re.match(r"### (([IVX]+)\. .+)", line)
            if m:
                n = len([b for b in sec.blocks if b[0] == "h2"]) + 1
                sec.blocks.append(["h2", mark() + m.group(1), f"s{n}", page_label(pdf)])
                continue
            m = re.match(r"\{signature\} (.+)", line)
            if m:
                if sec.blocks and sec.blocks[-1][0] == "signature":
                    sec.blocks[-1][1].append(mark() + m.group(1))
                else:
                    sec.blocks.append(["signature", [mark() + m.group(1)]])
                continue
            m = re.match(r"\{(item|quote|qsource)\} (.+)", line)
            if m:
                sec.blocks.append([m.group(1), mark() + m.group(2)])
                continue
            m = re.match(r"\[\^(\d+)\]: (.+)", line)
            if m:
                NOTES[m.group(1)] = m.group(2)
                continue
            if line.startswith("+ "):
                prev = last_text_block()
                if prev is None:
                    sys.exit(f"page {pdf}: a line carries on, but nothing is open: {line[:60]!r}")
                rest = line[2:]
                joined = layout.join_lines(prev[1], rest, words)
                cut = len(joined) - len(rest)
                if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                    cut += re.match(r"[^\s]*", rest).end()          # after the word the page broke
                prev[1] = joined[:cut] + mark() + joined[cut:]
                continue
            if re.match(r"[{#\[>|]", line):
                sys.exit(f"page {pdf}: markup not understood: {line[:60]!r}")
            sec.blocks.append(["p", mark() + line])
    if pending:
        sys.exit(f"page markers with nowhere to go: {pending}")
    return secs


# ---------------------------------------------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------------------------------------------

def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(h, kicker=None, marks=""):
    out = '<div class="chapter-header">'
    if kicker:
        out += f'<p class="chapter-kicker">{marks}{kicker}</p>'
    out += f'<h1 class="chapter-title">{"" if kicker else marks}{h}</h1>'
    return out + '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>'


class Notes:
    """The chapter's footnotes, set at its end, each linked to its mark and back."""

    def __init__(self):
        self.used = []

    def ref(self, n):
        if n not in NOTES:
            sys.exit(f"reference {n} but no such note")
        self.used.append(n)
        return (f'<a class="fn-ref" id="fnref-{n}" href="#fn-{n}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{n}</sup></a>')

    def html(self):
        if not self.used:
            return ""
        rows = [f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{n}"><p>'
                f'<a class="fn-back" href="#fnref-{n}" title="Back to the text">{n}.</a> {typeset(NOTES[n])}</p></aside>'
                for n in self.used]
        heading = "Note" if len(self.used) == 1 else "Notes"
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                f'<h2 class="footnotes-heading">{heading}</h2>' + "\n".join(rows) + "</section>")


def body_html(sec, notes):
    out = []
    after = "heading"
    quote = []

    def close_quote():
        if quote:
            out.append('<blockquote class="set-in">' + "".join(quote) + "</blockquote>")
            quote.clear()

    for b in sec.blocks:
        kind = b[0]
        if kind not in ("quote", "qsource"):
            close_quote()
        if kind == "h2":
            out.append(f'<h2 class="section-heading" id="{b[2]}">{typeset(b[1])}</h2>')
        elif kind == "p":
            bare = re.sub(PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", b[1])
            if after == "heading":
                cls = ' class="first"'
            elif after == "display" and re.match(r"[a-z]", bare):
                cls = ' class="cont"'
            else:
                cls = ""
            out.append(f"<p{cls}>{typeset(b[1], notes.ref)}</p>")
        elif kind == "item":
            m = re.match(r"((?:\x03[^\x04]*\x04)*)(\d+\.)\s+(.*)", b[1], re.S)
            num, rest = (m.group(1) + m.group(2), m.group(3)) if m else ("", b[1])
            out.append(f'<p class="point"><span class="item-num">{typeset(num)}</span> {typeset(rest, notes.ref)}</p>')
        elif kind == "quote":
            quote.append(f"<p>{typeset(b[1], notes.ref)}</p>")
        elif kind == "qsource":
            quote.append(f'<p class="quote-source">{typeset(b[1], notes.ref)}</p>')
        elif kind == "signature":
            out.append('<div class="signature">' + "".join(f"<p>{typeset(l)}</p>" for l in b[1]) + "</div>")
        if kind == "h2":
            after = "heading"
        elif kind in ("item", "quote", "qsource"):
            after = "display"
        else:
            after = "text"
    close_quote()
    return out


def doc_title(sec):
    return f"{sec.kicker}: {plain(sec.title)}" if sec.kicker else plain(sec.title)


def section_doc(sec):
    notes = Notes()
    head = header(typeset(sec.title), sec.kicker, typeset(sec.marks))
    body = "\n".join(body_html(sec, notes))
    return page_doc(doc_title(sec), head + body + notes.html())


def title_page():
    return page_doc(TITLE, f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">{pb("i")}{pb("ii")}{pb("iii")}1926 · Anamnesis Edition</p>
  <h1 class="book-title">Religion in the Making</h1>
  <p class="colophon-small"><span class="sc">Lowell Lectures</span>, 1926</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Alfred North Whitehead</p>
  <p class="book-author-sub">F.R.S., Sc.D. (Cambridge), Hon. D.Sc. (Manchester), Hon. LL.D. (St. Andrews), Hon. D.Sc.
  (Univ. of Wisconsin), Hon. Sc.D. (Harvard)<br/>
  <i>Fellow of Trinity College in the University of Cambridge and Professor of Philosophy in Harvard University</i></p>
  <p class="colophon-small">New York · The Macmillan Company · 1926</p>
  <p class="colophon-small">{pb("iv")}Copyright, 1926, by The Macmillan Company. Set up and electrotyped.
  Published September, 1926.</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def dedication_page():
    return page_doc("Dedication", f"""<div class="dedication-page">
  <p class="centre">{pb("v")}{pb("vi")}To</p>
  <p class="centre"><span class="sc">E. W.</span></p>
</div>""")


# The Contents as printed (pp. ix-x): each chapter's first page, then its sections'
CONTENTS = {"I": (13, [13, 18, 20, 23, 28, 38, 42]), "II": (47, [47, 58, 67, 74]),
            "III": (83, [83, 86, 88, 94, 100, 105, 111]), "IV": (123, [123, 131, 139, 149, 158])}


def chapter_first_page(s):
    """The printed page of a chapter's first page of text (its half-title and blank stand before it)."""
    return int(page_label(s.first))


def contents_page(secs):
    """The Contents as printed, each chapter and section linked; the pages checked against the text."""
    rows = ['<ul class="toc-list">',
            '<li><a href="preface.xhtml">Preface</a> <span class="toc-pg">vii</span></li></ul>']
    for s in secs:
        if s.kind != "chapter":
            continue
        num = s.kicker.split()[1]
        page, pages = CONTENTS[num]
        heads = [b for b in s.blocks if b[0] == "h2"]
        got = [int(b[3]) for b in heads]
        if chapter_first_page(s) != page or got != pages:
            sys.exit(f"{s.kicker}: the Contents give {page} {pages}, the text {chapter_first_page(s)} {got}")
        mark = pb("x") if num == "IV" else ""
        rows.append(f'<h2 class="toc-group">{mark}<a href="{s.file}">{s.kicker}. {typeset(s.title)}</a> '
                    f'<span class="toc-pg">{page}</span></h2><ul class="toc-list">')
        for b in heads:
            rows.append(f'<li><a href="{s.file}#{b[2]}">{typeset(plain(b[1]))}</a> <span class="toc-pg">{b[3]}</span></li>')
        rows.append("</ul>")
    rows.append('<ul class="toc-list"><li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", header("Contents", marks=pb("ix")) + "\n".join(rows))


def nav_doc(secs, page_targets):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="preface.xhtml">Preface</a></li>',
           '<li><a href="contents.xhtml">Contents</a></li>']
    for s in secs:
        if s.kind == "front":
            continue
        heads = [b for b in s.blocks if b[0] == "h2"]
        sub = "".join(f'<li><a href="{s.file}#{b[2]}">{html.escape(plain(b[1]))}</a></li>' for b in heads)
        toc.append(f'<li><a href="{s.file}">{html.escape(doc_title(s))}</a>' + (f"<ol>{sub}</ol>" if sub else "") + "</li>")
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    first = next(s for s in secs if s.kind == "chapter")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="{first.file}">Chapter I</a></li>
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scan it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>{TITLE}</dc:title>
<dc:creator id="author">{AUTHOR}</dc:creator>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>{YEAR}</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>{html.escape(DESCRIPTION)}</dc:description>
<dc:source>{SCAN}</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityFeature">tableOfContents</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, the printed page numbers, and linked footnotes.</meta>
<meta property="pageBreakSource">Religion in the Making, The Macmillan Company, New York, 1926</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    secs = sections_from_text(load_pages(), words)

    docs = {}
    with Image.open(COVER) as im:
        cw, ch = im.size
    docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                   f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["dedication.xhtml"] = dedication_page()
    for s in secs:                      # the Preface comes before the Contents, as printed
        if s.kind == "front":
            docs[s.file] = section_doc(s)
    docs["contents.xhtml"] = contents_page(secs)
    for s in secs:
        if s.kind != "front":
            docs[s.file] = section_doc(s)
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    order = {l: i for i, l in enumerate([*ROMAN, *map(str, range(1, 1000))])}
    page_targets.sort(key=lambda t: order[t[0]])
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1}, key=order.get)}")
    want = ROMAN + [str(n) for n in range(11, reconcile.printed_page(LAST) + 1)]
    lost = [l for l in want if l not in set(labels)]
    if lost:
        sys.exit(f"pages with no marker: {lost}")
    nnotes = "".join(docs.values()).count('class="fn-ref"')
    if nnotes != len(NOTES):
        sys.exit(f"{nnotes} note marks for {len(NOTES)} notes")

    files = list(docs)
    images = ["cover.jpg"]
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        z.write(COVER, "OEBPS/images/cover.jpg", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} sections, "
          f"{len(page_targets)} page markers, {nnotes} footnotes")


if __name__ == "__main__":
    main()
