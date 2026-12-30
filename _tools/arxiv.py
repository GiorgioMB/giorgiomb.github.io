#!/usr/bin/env python3
"""Refresh the abstracts on the publications page from arXiv.

    python3 _tools/arxiv.py

Each abstract on _pages/publications.html carries the date of the text it shows, in data-as-of.
When arXiv has a version newer than that date, its abstract replaces the one on the page and the
date moves forward. An abstract written in by hand before arXiv announces it keeps that day's date,
so it stays until the new version appears. If arXiv cannot be reached the page is left as it is,
and the build goes on. The deploy workflow runs this before building, on every push and once a week.
Only the standard library is used.
"""
import html
import os
import re
import sys
import urllib.request
import unicodedata
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "_pages", "publications.html")
API = "https://export.arxiv.org/api/query?id_list={ids}&max_results={n}"
ATOM = "{http://www.w3.org/2005/Atom}"

# ---------- the LaTeX of arXiv abstracts, as HTML ----------

SYMBOLS = {
    "times": "×", "cdot": "·", "approx": "≈", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠",
    "pm": "±", "infty": "∞", "to": "→", "sim": "∼", "propto": "∝", "in": "∈", "ll": "≪", "gg": "≫", "ldots": "…",
    "cdots": "⋯", "dots": "…", "%": "%", ",": "\u2009", ";": "\u2009", " ": " ", "{": "{", "}": "}", "_": "_", "&": "&amp;",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "eta": "η", "theta": "θ",
    "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ",
    "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Sigma": "Σ", "Phi": "Φ", "Omega": "Ω",
}
WORDS = {"max", "min", "log", "exp", "sup", "inf", "lim", "det", "sin", "cos", "arg", "deg"}
PLAIN = {"mathtt", "texttt", "mathrm", "textrm", "text", "mathcal", "mathbb", "mathsf", "operatorname", "mathbf", "boldsymbol", "mbox"}
ACCENTS = {"hat": "\u0302", "widehat": "\u0302", "bar": "\u0304", "tilde": "\u0303", "widetilde": "\u0303", "check": "\u030c", "dot": "\u0307", "vec": "\u20d7"}
STYLE = {"emph": "em", "textit": "i", "textbf": "strong"}


def group(s, i):
    """The argument at s[i]: a braced group or a single token."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i < len(s) and s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            if s[j] == "\\":
                j += 2
                continue
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            if depth == 0:
                return s[i + 1 : j], j + 1
            j += 1
        return s[i + 1 :], len(s)
    m = re.match(r"\\[A-Za-z]+|\\.|.", s[i:], re.S)
    return (m.group(0), i + len(m.group(0))) if m else ("", i)


REL = {"approx", "leq", "le", "geq", "ge", "neq", "ne", "in", "sim", "propto", "to", "ll", "gg"}
BIN = {"times", "cdot", "pm"}


def tidy(t):
    """An operation at the start of a formula is a sign, as in 10^{-9}: no space around it; none at the end either."""
    t = re.sub(r"^[\x01\x02]([^\x01\x02<]+)[\x01\x02]", r"\1", t)
    return t.rstrip("\x01\x02")


def math(s):
    """A formula as HTML: letters in italics, scripts raised or lowered, and spaced as TeX spaces it."""
    t = tidy(_math(s))
    # a relation takes a space on each side, a binary operation a thin one; neither at the ends
    t = t.replace("\x01", " ").replace("\x02", "\u2009")
    return t


def _math(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            name, i = m.group(1), i + len(m.group(0))
            if name in PLAIN:
                a, i = group(s, i)
                out.append(html.escape(re.sub(r"\\([A-Za-z]+)", r"\1", a).replace("{", "").replace("}", "")))
            elif name == "sqrt":
                a, i = group(s, i)
                inner = _math(a)
                out.append("√" + (inner if len(a) == 1 else f"({inner})"))
            elif name in ("frac", "tfrac", "dfrac"):
                a, i = group(s, i)
                b, i = group(s, i)
                out.append(f"{_math(a)}/{_math(b)}")
            elif name in ACCENTS:
                # the accent goes on the last letter of its argument, inside the italics
                a, i = group(s, i)
                inner = re.sub(r"(\w)(?=(?:</\w+>)*$)", lambda m: unicodedata.normalize("NFC", m.group(1) + ACCENTS[name]), _math(a))
                out.append(inner)
            elif name in WORDS:
                # an operator is set off from what it follows and from its argument, which may come after a script
                before = re.sub(r"<[^>]+>", "", "".join(out))
                script = re.match(r"\s*[_^]", s[i:])
                word = ("\u2009" if re.search(r"[\w)}\]]$", before) else "") + name
                if script:
                    tag = "sup" if script.group(0).strip() == "^" else "sub"
                    a, i = group(s, i + script.end())
                    word += f"<{tag}>{tidy(_math(a))}</{tag}>"
                out.append(word + (" " if re.match(r"\s*[A-Za-z0-9\\]", s[i:]) else ""))
            elif name in REL:
                out.append("\x01" + SYMBOLS[name] + "\x01")
            elif name in BIN:
                out.append("\x02" + SYMBOLS[name] + "\x02")
            elif name in SYMBOLS:
                out.append(SYMBOLS[name])
            elif name in ("left", "right", "big", "Big", "bigl", "bigr", "quad", "qquad", "displaystyle"):
                pass
            else:
                out.append(html.escape(name))
        elif c in "^_":
            a, i = group(s, i + 1)
            tag = "sup" if c == "^" else "sub"
            out.append(f"<{tag}>{tidy(_math(a))}</{tag}>")
        elif c in "{} ":
            # braces only group, and spaces do not count in mathematics
            i += 1
        elif c.isalpha():
            out.append(f"<i>{c}</i>")
            i += 1
        elif c in "=<>":
            out.append("\x01" + html.escape(c) + "\x01")
            i += 1
        elif c in "+-":
            out.append("\x02" + ("−" if c == "-" else "+") + "\x02")
            i += 1
        else:
            out.append(html.escape(c))
            i += 1
    return "".join(out)


def tex_to_html(s):
    s = " ".join(s.split())
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "$":
            j = s.find("$", i + 1)
            j = len(s) if j < 0 else j
            out.append(math(s[i + 1 : j]))
            i = j + 1
        elif c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            name, i = m.group(1), i + len(m.group(0))
            if name in STYLE:
                a, i = group(s, i)
                out.append(f"<{STYLE[name]}>{tex_to_html(a)}</{STYLE[name]}>")
            elif name in PLAIN:
                a, i = group(s, i)
                out.append(tex_to_html(a))
            elif name in SYMBOLS:
                out.append(SYMBOLS[name])
            else:
                out.append(html.escape(name))
        elif c == "'":
            out.append("’")
            i += 1
        elif c == "~":
            out.append("\u00a0")
            i += 1
        else:
            out.append(html.escape(c, quote=False))
            i += 1
    return "".join(out).strip()


# ---------- arXiv ----------

def fetch(ids):
    url = API.format(ids=",".join(ids), n=len(ids))
    req = urllib.request.Request(url, headers={"User-Agent": "giorgiomb.github.io site build (mailto:gmicaletto@uchicago.edu)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        feed = ET.fromstring(r.read())
    out = {}
    for e in feed.findall(ATOM + "entry"):
        ident = e.findtext(ATOM + "id") or ""
        m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5})", ident)
        summary = e.findtext(ATOM + "summary")
        if m and summary:
            out[m.group(1)] = {"updated": (e.findtext(ATOM + "updated") or "")[:10], "abstract": tex_to_html(summary)}
    return out


def refresh(page, remote):
    changed = []

    def one(m):
        art = m.group(0)
        ax = re.search(r'href="https://arxiv\.org/abs/([0-9.]+)"', art)
        ab = re.search(r'<p class="abstract"([^>]*)>([\s\S]*?)</p>', art)
        if not (ax and ab) or ax.group(1) not in remote:
            return art
        new = remote[ax.group(1)]
        attrs = ab.group(1)
        mine = re.search(r'data-as-of="([0-9-]+)"', attrs)
        if mine and mine.group(1) >= new["updated"]:
            return art
        attrs = re.sub(r'\s*data-as-of="[^"]*"', "", attrs) + f' data-as-of="{new["updated"]}"'
        if " ".join(ab.group(2).split()) != new["abstract"]:
            changed.append(ax.group(1))
        return art[: ab.start()] + f'<p class="abstract"{attrs}>{new["abstract"]}</p>' + art[ab.end() :]

    page = re.sub(r'<article class="pair prop"[\s\S]*?</article>', one, page)
    return page, changed


def main():
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    ids = sorted(set(re.findall(r'<article class="pair prop"[\s\S]*?href="https://arxiv\.org/abs/([0-9.]+)"', page)))
    if not ids:
        return
    try:
        remote = fetch(ids)
    except Exception as e:  # arXiv being down must not stop the site from building
        print(f"arXiv could not be reached ({e}); the abstracts stay as they are.")
        return
    page, changed = refresh(page, remote)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(page)
    print("abstracts updated from arXiv:", ", ".join(changed) if changed else "none")


if __name__ == "__main__":
    main()
