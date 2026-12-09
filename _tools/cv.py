#!/usr/bin/env python3
"""Build the CV page and PDFs from _cv/main.tex.

    python3 _tools/cv.py          writes _pages/cv.html
    python3 _tools/cv.py --pdf    also compiles assets/pdf/Micaletto-CV.pdf and assets/pdf/Micaletto-CV-Industry.pdf

The .tex has one switch, \\ifindustry. The page carries both versions and lets the reader choose;
the PDFs are compiled once with the switch off (academic) and once with it on (industry).
Only the standard library is used, so the deploy workflow can run this as it is.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "_cv", "main.tex")
PAGE = os.path.join(ROOT, "_pages", "cv.html")
PDF_DIR = os.path.join(ROOT, "assets", "pdf")
SITE = "https://giorgiomb.github.io"


# ---------- reading the .tex ----------

def strip_comments(s):
    out = []
    for line in s.split("\n"):
        m = re.search(r"(?<!\\)%", line)
        out.append(line[: m.start()] if m else line)
    return "\n".join(out)


def read_group(s, i):
    """s[i] is '{': return (inside, index after the closing brace)."""
    assert s[i] == "{", s[i : i + 30]
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1 : j], j + 1
        j += 1
    raise ValueError("unbalanced braces near: " + s[i : i + 60])


def read_args(s, i, n):
    args = []
    for _ in range(n):
        while s[i].isspace():
            i += 1
        a, i = read_group(s, i)
        args.append(a)
    return args, i


# ---------- LaTeX text to HTML ----------

SIMPLE = {"&": "&amp;", "%": "%", "#": "#", "_": "_", "$": "$", " ": " ", ",": "\u2009", "{": "{", "}": "}"}
WORDS = {"LaTeX": "LaTeX", "TeX": "TeX", "textbar": "|", "times": "×", "approx": "≈", "ldots": "…", "dots": "…"}
DROP = {"ninept", "selectfont", "centering", "par", "relax", "noindent", "small", "footnotesize"}
WRAP = {"textbf": "strong", "textit": "i", "emph": "em", "textsuperscript": "sup", "textsubscript": "sub"}


def url_of(raw):
    return re.sub(r"\\([%#_&])", r"\1", raw.strip())


def plain(t):
    """Typography for a run of plain text: dashes, quotes, and HTML escaping."""
    t = t.replace("---", "—").replace("--", "–").replace("``", "“").replace("''", "”")
    t = re.sub(r"(?<=\w)'", "’", t)
    return html.escape(t, quote=False)


def text(s, links=True):
    out, buf, i = [], [], 0

    def flush():
        if buf:
            out.append(plain("".join(buf)))
            buf.clear()

    def emit(fragment):
        flush()
        out.append(fragment)

    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+)", s[i:])
            if not m:
                ch = SIMPLE.get(s[i + 1], "")
                if ch == "&amp;":
                    ch = "&"
                buf.append(ch)
                i += 2
                continue
            name, i = m.group(1), i + len(m.group(0))
            if name == "href":
                (u, t), i = read_args(s, i, 2)
                inner = text(t, links)
                emit(f'<a href="{html.escape(url_of(u))}">{inner}</a>' if links else inner)
            elif name in WRAP:
                (a,), i = read_args(s, i, 1)
                emit(f"<{WRAP[name]}>{text(a, links)}</{WRAP[name]}>")
            elif name == "lk":
                (a,), i = read_args(s, i, 1)
                emit(text(a, links))
            elif name in WORDS:
                buf.append(WORDS[name])
                if i < len(s) and s[i] == "{" and s[i + 1 : i + 2] == "}":
                    i += 2
            elif name in DROP:
                pass
            else:
                # an unknown command keeps the text of its arguments
                while i < len(s) and s[i] == "{":
                    a, i = read_group(s, i)
                    emit(text(a, links))
        elif c == "{":
            a, i = read_group(s, i)
            emit(text(a, links))
        elif c == "$":
            j = s.index("$", i + 1)
            emit(text(s[i + 1 : j].replace(" ", ""), links))
            i = j + 1
        elif c == "~":
            buf.append("\u00a0")
            i += 1
        else:
            buf.append(c)
            i += 1
    flush()
    return re.sub(r"\s+", " ", "".join(out)).strip()


# ---------- the structure of the CV ----------

MARK = re.compile(r"\\(cvsection|org|role|item|paper|webmore|ifindustry|else|fi|begin\{itemize\}|end\{itemize\})(?![A-Za-z])")


def web_arg(head, name):
    m = re.search(r"\\" + name + r"(?![A-Za-z])", head)
    if not m:
        return ""
    (a,), _ = read_args(head, m.end(), 1)
    return text(a)


def parse(tex):
    body = tex[tex.index(r"\begin{document}") + len(r"\begin{document}") : tex.index(r"\end{document}")]
    head, body = body[: body.index(r"\cvsection")], body[body.index(r"\cvsection") :]
    # the contacts are the absolute links of the header; the web-only paragraphs keep their own links
    contacts = [(url_of(u), text(t, False)) for u, t in re.findall(r"\\href\{([^}]*)\}\{\\lk\{([^}]*)\}\}", head) if re.match(r"(https?:|mailto:)", u)]
    web = {"intro": web_arg(head, "webintro"), "editions": web_arg(head, "webeditions")}
    blocks, versions, item = [], [], None

    def version():
        return versions[-1] if versions else None

    def close():
        nonlocal item
        if item is not None and item["html"].strip():
            item["html"] = text(item["html"])
            blocks.append(item)
        item = None

    i = 0
    while True:
        m = MARK.search(body, i)
        if item is not None:
            item["html"] += body[i : m.start() if m else len(body)]
        if not m:
            break
        kind, i = m.group(1), m.end()
        close()
        if kind == "cvsection":
            (title,), i = read_args(body, i, 1)
            blocks.append({"kind": "section", "title": text(title), "v": version()})
        elif kind == "org":
            (name, place), i = read_args(body, i, 2)
            blocks.append({"kind": "org", "name": text(name), "place": text(place), "v": version()})
        elif kind == "role":
            (title, dates), i = read_args(body, i, 2)
            blocks.append({"kind": "role", "title": text(title), "dates": text(dates), "v": version()})
        elif kind == "item":
            item = {"kind": "item", "html": "", "v": version()}
        elif kind == "paper":
            (who, year, title, note, arxiv), i = read_args(body, i, 5)
            blocks.append({"kind": "paper", "who": text(who), "year": text(year), "title": text(title), "note": text(note), "arxiv": arxiv.strip(), "v": version()})
        elif kind == "webmore":
            (a,), i = read_args(body, i, 1)
            blocks.append({"kind": "more", "html": text(a), "v": version()})
        elif kind == "ifindustry":
            versions.append("industry")
        elif kind == "else":
            versions[-1] = "academic"
        elif kind == "fi":
            versions.pop()
        elif kind in ("begin{itemize}", "end{itemize}"):
            blocks.append({"kind": "list-" + ("open" if kind.startswith("begin") else "close"), "v": version()})
    close()
    return contacts, web, blocks


# ---------- what the rest of the site says about each entry ----------

def site_index():
    """Papers by arXiv id, from the publications page; project pages by the links they contain."""
    with open(os.path.join(ROOT, "_pages", "publications.html"), encoding="utf-8") as f:
        pubs = f.read()
    papers = {}
    for m in re.finditer(r'<article class="pair prop"[^>]*?id="(prop-\d+)"[^>]*>([\s\S]*?)</article>', pubs):
        anchor, art = m.groups()
        ax = re.search(r'href="https://arxiv\.org/abs/([0-9.]+)"', art)
        st = re.search(r'<p class="statement"><span class="tav">(Proposition [IVX]+)\.</span>([\s\S]*?)</p>', art)
        if not (ax and st):
            continue
        inst = re.search(r'<div class="instruments">([\s\S]*?)</div>', art)
        links = [a for a in re.findall(r"<a [^>]*>[\s\S]*?</a>", inst.group(1)) if "arxiv.org" not in a] if inst else []
        ab = re.search(r'<p class="abstract"[^>]*>([\s\S]*?)</p>', art)
        title = re.search(r'<span class="title">([\s\S]*?)</span>', art)
        papers[ax.group(1)] = {
            "anchor": anchor,
            "label": st.group(1),
            "statement": st.group(2).strip(),
            "links": links,
            "abstract": ab.group(1).strip() if ab else "",
            "title": title.group(1).strip().rstrip(".") if title else "",
        }
    projects = {}
    for name in sorted(os.listdir(os.path.join(ROOT, "_projects"))):
        with open(os.path.join(ROOT, "_projects", name), encoding="utf-8") as f:
            page = f.read()
        url = re.search(r"^permalink:\s*(\S+)", page, re.M).group(1)
        title = re.search(r"^title:\s*(.+)$", page, re.M).group(1).strip()
        for h in re.findall(r'href="(https?://[^"]+)"', page):
            projects.setdefault(h.rstrip("/"), (url, title))
    return papers, projects


# ---------- the page ----------

MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def slug(*parts):
    s = "-".join(re.sub(r"<[^>]+>", "", p) for p in parts).lower()
    return "cv-" + re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60]


def plain_of(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


def span_of(dates, today):
    """'Sep 2025 – Jun 2030 (expected)' as (start, end, expected), in years."""
    found = re.findall(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\.? (\d{4})", dates)
    if not found:
        return None
    t = lambda mon, yr: int(yr) + MONTHS[mon] / 12
    start = t(*found[0])
    if len(found) > 1:
        end = t(*found[1]) + 1 / 12
    else:
        end = today if re.search(r"present", dates, re.I) else start + 1 / 12
    return start, end, bool(re.search(r"expected", dates, re.I))


def chronology(rows, today):
    """The roles as bars on a time axis: study in blue, work in red, what is still to come in yellow."""
    if not rows:
        return ""
    y0 = int(min(r["start"] for r in rows))
    y1 = int(max(r["end"] for r in rows)) + 1
    W, L, R, top, RH = 800, 6, 6, 34, 25
    H = top + RH * len(rows) + 6
    X = lambda t: L + (t - y0) / (y1 - y0) * (W - L - R)
    out = [f'<svg viewBox="0 0 {W} {H}" class="cv-chrono-svg" role="group" aria-label="The entries below on a time axis, from {y0} to {y1}" data-y0="{y0}" data-y1="{y1}" data-x0="{L}" data-x1="{W - R}">']
    for y in range(y0, y1 + 1):
        x = X(y)
        out.append(f'<line x1="{x:.1f}" y1="{top - 12}" x2="{x:.1f}" y2="{H}" class="cv-tick"/>')
        if y < y1:
            out.append(f'<text x="{x + 5:.1f}" y="{top - 16}" class="cv-year">{y}</text>')
    xt = X(today)
    for k, r in enumerate(rows):
        y = top + RH * k + RH / 2
        a, b = X(r["start"]), X(r["end"])
        done = min(b, xt) if r["expected"] else b
        cls = "cv-bar-study" if r["study"] else "cv-bar-work"
        label = html.escape(r["label"])
        live = ' data-present="1"' if r.get("present") else ""
        out.append(f'<a href="#{r["id"]}" data-start="{r["start"]:.4f}" data-end="{r["end"]:.4f}"{live}><title>{label}, {html.escape(r["dates"])}</title>')
        out.append(f'<rect x="{a:.1f}" y="{y - 4.5:.1f}" width="{max(done - a, 2):.1f}" height="9" class="{cls}"/>')
        if r["expected"]:
            out.append(f'<rect x="{done:.1f}" y="{y - 4.5:.1f}" width="{max(b - done, 0):.1f}" height="9" class="cv-bar-ahead"/>')
        fits_right = b + 8 + 6.3 * len(r["label"]) <= W
        tx, anchor = (b + 8, "start") if fits_right else (a - 8, "end")
        out.append(f'<text x="{tx:.1f}" y="{y + 4:.1f}" text-anchor="{anchor}" class="cv-label">{label}</text></a>')
    out.append(f'<line x1="{xt:.1f}" y1="{top - 12}" x2="{xt:.1f}" y2="{H}" class="cv-today"/>')
    out.append(f'<text x="{xt - 5:.1f}" y="{top - 16}" text-anchor="end" class="cv-today-label">today</text>')
    out.append("</svg>")
    return "".join(out)


def vattr(v):
    return f' data-version="{v}"' if v else ""


YEAR_PAREN = re.compile(r"\s*\(([^()]*\b(?:19|20)\d{2}[^()]*)\)")


def split_date(h):
    """Take an entry's date out of its text, for the margin: '(Oct 2026, open source)' leaves '(open source)'."""
    m = YEAR_PAREN.search(h)
    if not m:
        return h, ""
    parts = [p.strip() for p in m.group(1).split(",")]
    dated = [p for p in parts if re.search(r"\b(?:19|20)\d{2}\b", p)]
    rest = [p for p in parts if p not in dated]
    keep = " (" + ", ".join(rest) + ")" if rest else ""
    return (h[: m.start()] + keep + h[m.end() :]).strip(), ", ".join(dated)


def entries(blocks, papers, projects, today):
    """The sections of the CV as HTML, and the roles for the chronology."""
    titles = {p["title"]: "/publications/#" + p["anchor"] for p in papers.values() if p["title"]}

    def crosslink(h):
        # a paper named in an entry leads to where the site states it
        for t, u in titles.items():
            h = h.replace("<i>" + t + "</i>", '<i><a href="' + u + '">' + t + "</a></i>")
        return h

    def project_of(h):
        for href in re.findall(r'href="([^"]+)"', h):
            hit = projects.get(href.rstrip("/"))
            if hit:
                return hit
        return None

    parts, rows = [], []
    in_section, org, section, k, n_abs = False, None, "", 0, 0
    while k < len(blocks):
        b = blocks[k]
        kind, v = b["kind"], b.get("v")
        if kind == "section":
            if in_section:
                parts.append("  </section>\n")
            section, org, in_section = b["title"], None, True
            parts.append(f'\n  <section class="cv-section"{vattr(v)}>\n    <h2>{b["title"]}</h2>\n')
        elif kind == "org":
            org = b
            parts.append(f'    <div class="pair cv-org"{vattr(v)}>\n      <h3>{b["name"]}</h3>\n      <aside class="gloss"><p>{b["place"]}</p></aside>\n    </div>\n')
        elif kind == "role":
            rid = slug(org["name"] if org else "", plain_of(b["title"]))
            parts.append(f'    <div class="pair cv-role" id="{rid}"{vattr(v)}>\n      <p>{b["title"]}</p>\n      <aside class="gloss date"><p>{b["dates"]}</p></aside>\n    </div>\n')
            sp = span_of(b["dates"], today)
            if sp:
                short = re.split(r" – | \(", plain_of(b["title"]))[0].strip()
                place = org["name"] if org else ""
                label = short if (not place or "University" in short) else short + ", " + place
                rows.append({"start": sp[0], "end": sp[1], "expected": sp[2], "present": bool(re.search(r"present", b["dates"], re.I)), "id": rid, "label": label, "dates": plain_of(b["dates"]), "study": section.lower().startswith("education")})
        elif kind == "more":
            parts.append(f'    <p class="cv-more"{vattr(v)}>{crosslink(b["html"])}</p>\n')
        elif kind == "list-open":
            j, items = k + 1, []
            while j < len(blocks) and blocks[j]["kind"] != "list-close":
                items.append(blocks[j])
                j += 1
            k = j
            if items and all(x["kind"] == "paper" for x in items):
                for p in items:
                    meta = papers.get(p["arxiv"], {})
                    n_abs += 1
                    if p["arxiv"]:
                        title = f'<a class="title" href="https://arxiv.org/abs/{p["arxiv"]}">{p["title"]}</a>'
                    else:
                        title = f'<span class="title">{p["title"]}</span>'
                    note = f' {p["note"]}.' if p["note"] else ""
                    links = list(meta.get("links", []))
                    if meta.get("abstract"):
                        links.append(f'<button type="button" class="reveal" aria-expanded="false" aria-controls="cv-abs{n_abs}">Abstract</button>')
                    side = f"<p>{p['year']}</p>"
                    if meta:
                        side += f'<p><a href="/publications/#{meta["anchor"]}">{meta["label"]}</a></p>'
                    html_ = f'    <article class="pair cv-pub"{vattr(p.get("v"))}>\n      <div>\n'
                    who = p["who"] if plain_of(p["who"]).endswith(".") else p["who"] + "."
                    html_ += f'        <p class="cv-cite">{title}. {who}{note}</p>\n'
                    if meta:
                        html_ += f'        <p class="cv-result">{meta["statement"]}</p>\n'
                    if links:
                        html_ += '        <div class="instruments">' + "".join(links) + "</div>\n"
                    if meta.get("abstract"):
                        html_ += f'        <p class="abstract" id="cv-abs{n_abs}" hidden>{meta["abstract"]}</p>\n'
                    html_ += f'      </div>\n      <aside class="gloss cv-meta">{side}</aside>\n    </article>\n'
                    parts.append(html_)
            elif items and org is None and all(x["kind"] == "item" and split_date(x["html"])[1] for x in items):
                # dated entries keep their dates in the margin, as the news does
                for x in items:
                    h, when = split_date(x["html"])
                    proj = project_of(h)
                    side = f"<p>{when}</p>"
                    if proj:
                        side += f'<p><a href="{proj[0]}">The project on this site</a></p>'
                    parts.append(f'    <div class="pair cv-dated"{vattr(x.get("v"))}>\n      <p>{crosslink(h)}</p>\n      <aside class="gloss date">{side}</aside>\n    </div>\n')
            else:
                lis = "".join(f'      <li{vattr(x.get("v"))}>{crosslink(x["html"])}</li>\n' for x in items if x["kind"] == "item")
                parts.append('    <ul class="cv-items">\n' + lis + "    </ul>\n")
        k += 1
    if in_section:
        parts.append("  </section>\n")
    rows.sort(key=lambda r: (r["start"], r["end"]))
    return "".join(parts), rows


PAGE_TEMPLATE = """---
layout: null
title: CV
permalink: /cv/
nav: true
nav_order: 4
---
{% comment %}Generated from _cv/main.tex by _tools/cv.py; edit the .tex, not this file. The raw tag keeps Liquid from reading the page.{% endcomment %}{% raw %}
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CV · Giorgio Micaletto</title>
<script>try{var t=localStorage.getItem("treatise-theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
<meta name="description" content="@DESC@">
<link rel="icon" href="/assets/treatise/favicon.svg?v=@V_FAVICON@" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/treatise/apple-touch-icon.png">
<link rel="canonical" href="@SITE@/cv/">
<link rel="alternate" type="application/pdf" href="@SITE@/assets/pdf/Micaletto-CV.pdf" title="CV, academic edition (PDF)">
<link rel="alternate" type="application/pdf" href="@SITE@/assets/pdf/Micaletto-CV-Industry.pdf" title="CV, industry edition (PDF)">
<link rel="alternate" type="text/plain" href="@SITE@/llms-full.txt" title="The whole site as plain text">
<meta property="og:type" content="profile">
<meta property="og:title" content="CV · Giorgio Micaletto">
<meta property="og:description" content="@DESC@">
<meta property="og:url" content="@SITE@/cv/">
<meta property="og:image" content="@SITE@/assets/treatise/og.png?v=@V_OG@">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Giorgio Micaletto, PhD student in Statistics at the University of Chicago, beside an engraving of the solid from Dürer’s Melencolia I.">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/assets/treatise/treatise.min.css?v=@V_CSS@">
@JSONLD@
</head>
<body>
<header class="page-head">
  @NAV@
</header>

<main class="folio cv" id="main" data-show="academic">
  <div class="pair cv-head">
    <div class="page-title">
      <h1>Curriculum vitæ</h1>
      <p class="cv-contact">
      @CONTACT@
      </p>
      @INTRO@
    </div>
    <figure class="cv-plate">
      <div class="plate-frame"><canvas class="plate" data-plate="dodeca" tabindex="0" role="img"
        aria-label="An engraved dodecahedron, twelve pentagonal faces, in the manner of Kepler's plate of the regular solids. Drag it, or use the arrow keys, to turn it."></canvas></div>
      <figcaption class="gloss"><p><span class="tav">Tav. IV</span>The dodecahedron, after <a href="https://en.wikipedia.org/wiki/Johannes_Kepler">Kepler</a>’s <a href="https://en.wikipedia.org/wiki/Harmonices_Mundi"><cite>Harmonices Mundi</cite></a> (1619). Drag to turn it.</p></figcaption>
    </figure>
  </div>

  <div class="pair cv-editions">
    <div>
      <div class="cv-tools">
        <div class="seg" role="radiogroup" aria-label="Edition">
          <input type="radio" id="cv-academic" name="cv-version" value="academic" checked><label for="cv-academic">Academic edition</label>
          <input type="radio" id="cv-industry" name="cv-version" value="industry"><label for="cv-industry">Industry edition</label>
        </div>
        <a class="cv-pdf" href="/assets/pdf/Micaletto-CV.pdf">PDF of this edition</a>
      </div>
      @EDITIONS@
    </div>
    <aside class="gloss"></aside>
  </div>

@CHRONO@
@BODY@
  @COLOPHON@
</main>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
(() => {
  const main = document.getElementById("main"), pdf = document.querySelector(".cv-pdf");
  const show = (v) => {
    main.dataset.show = v;
    pdf.href = v === "industry" ? "/assets/pdf/Micaletto-CV-Industry.pdf" : "/assets/pdf/Micaletto-CV.pdf";
    document.getElementById("cv-" + v).checked = true;
  };
  document.querySelectorAll('input[name="cv-version"]').forEach((r) =>
    r.addEventListener("change", () => {
      show(r.value);
      history.replaceState(null, "", r.value === "industry" ? "#industry" : location.pathname);
    })
  );
  if (location.hash === "#industry") show("industry");

  // The chronology's "today" moves on its own, a week at a time: it is set to the Monday of this week.
  const svg = document.querySelector(".cv-chrono-svg");
  if (svg) {
    const d = new Date(), monday = new Date(d.getFullYear(), d.getMonth(), d.getDate() - ((d.getDay() + 6) % 7));
    const now = monday.getFullYear() + monday.getMonth() / 12 + (monday.getDate() - 1) / 365;
    const y0 = +svg.dataset.y0, y1 = +svg.dataset.y1, x0 = +svg.dataset.x0, x1 = +svg.dataset.x1;
    const X = (t) => x0 + ((Math.min(Math.max(t, y0), y1) - y0) / (y1 - y0)) * (x1 - x0);
    const xt = X(now);
    svg.querySelectorAll("a[data-start]").forEach((a) => {
      const start = +a.dataset.start, end = a.dataset.present ? now : +a.dataset.end;
      const [done, ahead] = a.querySelectorAll("rect");
      const xa = X(start), xb = X(end), xd = ahead ? Math.min(xb, xt) : xb;
      done.setAttribute("width", Math.max(xd - xa, 2).toFixed(1));
      if (ahead) {
        ahead.setAttribute("x", xd.toFixed(1));
        ahead.setAttribute("width", Math.max(xb - xd, 0).toFixed(1));
      }
    });
    const line = svg.querySelector(".cv-today"), tag = svg.querySelector(".cv-today-label");
    if (line) { line.setAttribute("x1", xt.toFixed(1)); line.setAttribute("x2", xt.toFixed(1)); }
    if (tag) tag.setAttribute("x", (xt - 5).toFixed(1));
  }
})();
</script>
<script defer src="/assets/treatise/plates.min.js?v=@V_PLATES@"></script>
<script defer src="/assets/treatise/shared.min.js?v=@V_SHARED@"></script>
</body>
</html>
{% endraw %}
"""


def render(contacts, web, blocks, about_html, assets, papers, projects, today):
    body, rows = entries(blocks, papers, projects, today)
    # the e-mail is drawn in the page's type, as on the home page; the other contacts are links
    m = re.search(r'<button type="button" class="address"[\s\S]*?</button>', about_html)
    contact = [m.group(0)] if m else []
    contact += [f'<a href="{html.escape(u)}">{html.escape(t)}</a>' for u, t in contacts if not u.startswith("mailto:") and "giorgiomb.github.io" not in u]
    nav = re.search(r'<nav class="running-head"[\s\S]*?</nav>', about_html).group(0)
    nav = nav.replace(' aria-current="page"', "").replace('<a href="/cv/">CV</a>', '<a href="/cv/" aria-current="page">CV</a>')
    colophon = re.search(r'<footer class="colophon">[\s\S]*?</footer>', about_html).group(0)
    jsonld = re.search(r'<script type="application/ld\+json">[\s\S]*?</script>', about_html)
    intro = ""
    if web["intro"]:
        intro = f'<p class="cv-intro">{web["intro"]}</p>'
    editions = f'<p class="cv-editions-note"><span class="runin">Editions.</span> {web["editions"]}</p>' if web["editions"] else ""
    chrono = chronology(rows, today)
    figure = ""
    if chrono:
        figure = (
            '  <figure class="cv-chrono">\n    <div class="cv-chrono-scroll">' + chrono + "</div>\n"
            '    <figcaption class="gloss"><p><span class="tav">Tav. V</span>The years so far, drawn from the dates below: '
            "study in blue, research and work in red, and in yellow what is still to come. Each bar leads to its entry.</p></figcaption>\n  </figure>\n"
        )
    desc = "CV of Giorgio Micaletto, PhD student in Statistics at the University of Chicago: education, publications, research experience, projects, awards and skills, in an academic and an industry edition."
    fill = {
        "@DESC@": desc, "@SITE@": SITE, "@V_FAVICON@": assets["favicon.svg"], "@V_OG@": assets["og.png"],
        "@V_CSS@": assets["treatise.min.css"], "@V_PLATES@": assets["plates.min.js"], "@V_SHARED@": assets["shared.min.js"],
        "@JSONLD@": jsonld.group(0) if jsonld else "", "@NAV@": nav, "@CONTACT@": "\n      ".join(contact),
        "@INTRO@": intro, "@EDITIONS@": editions, "@CHRONO@": figure, "@BODY@": body, "@COLOPHON@": colophon,
    }
    page = PAGE_TEMPLATE
    for k, v in fill.items():
        page = page.replace(k, v)
    return page


def fingerprints():
    import hashlib
    out = {}
    for name in ["treatise.min.css", "demos.min.css", "shared.min.js", "plates.min.js", "favicon.svg", "og.png"]:
        with open(os.path.join(ROOT, "assets", "treatise", name), "rb") as f:
            out[name] = hashlib.sha256(f.read()).hexdigest()[:10]
    return out


# ---------- the PDFs ----------

def compile_pdfs(tex):
    os.makedirs(PDF_DIR, exist_ok=True)
    for industry, name in [(False, "Micaletto-CV.pdf"), (True, "Micaletto-CV-Industry.pdf")]:
        src = re.sub(r"^\\industry(true|false)\s*$", "\\\\industry" + ("true" if industry else "false"), tex, count=1, flags=re.M)
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "cv.tex"), "w", encoding="utf-8") as f:
                f.write(src)
            for _ in range(2):
                r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"], cwd=d, capture_output=True, text=True)
                if r.returncode:
                    sys.exit("pdflatex failed on the " + ("industry" if industry else "academic") + " version:\n" + r.stdout[-3000:])
            shutil.copy(os.path.join(d, "cv.pdf"), os.path.join(PDF_DIR, name))
        print("wrote", os.path.relpath(os.path.join(PDF_DIR, name), ROOT))


def main():
    import datetime
    with open(TEX, encoding="utf-8") as f:
        raw = f.read()
    contacts, web, blocks = parse(strip_comments(raw))
    with open(os.path.join(ROOT, "_pages", "about.html"), encoding="utf-8") as f:
        about = f.read()
    papers, projects = site_index()
    d = datetime.date.today()
    d -= datetime.timedelta(days=d.weekday())
    today = d.year + (d.month - 1) / 12 + (d.day - 1) / 365
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(render(contacts, web, blocks, about, fingerprints(), papers, projects, today))
    print("wrote", os.path.relpath(PAGE, ROOT), f"({sum(b['kind'] in ('item', 'paper') for b in blocks)} entries, {len(papers)} papers linked)")
    if "--pdf" in sys.argv:
        compile_pdfs(raw)


if __name__ == "__main__":
    main()
