#!/usr/bin/env python3
"""Write /llms.txt and /llms-full.txt from the built site.

    python3 _tools/llms.py _site

llms.txt is a short index in the format of llmstxt.org; llms-full.txt is the text of every page in
Markdown, in reading order, with the layout taken out: no plates, no figures, no interactive parts,
margin notes turned into notes, and the dates and places of the margins put back beside what they
date. It reads the pages after Jekyll has built them, so it always matches what the site serves.
Only the standard library is used.
"""
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urljoin

SITE = "https://giorgiomb.github.io"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SUB = str.maketrans("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎")
SUP = str.maketrans("0123456789+-−=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾")
# the home page's headings, said plainly
PLAIN = {"Postulates": "Postulates (research positions)", "Conjectures": "Conjectures (open problems)", "Errata": "Errata (views I have revised)", "Correspondence": "Correspondence (contact)"}
VERSION = {"academic": "academic edition only", "industry": "industry edition only"}


# ---------- a small DOM ----------

class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    @property
    def cls(self):
        return (self.attrs.get("class") or "").split()

    def find(self, pred):
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    return c
                r = c.find(pred)
                if r:
                    return r
        return None

    def find_all(self, pred, out=None):
        out = [] if out is None else out
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    out.append(c)
                c.find_all(pred, out)
        return out


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(path):
    b = Builder()
    with open(path, encoding="utf-8") as f:
        b.feed(f.read())
    return b.root


def is_(tag=None, cls=None):
    return lambda n: (tag is None or n.tag == tag) and (cls is None or cls in n.cls)


# ---------- HTML to Markdown ----------

def email(n):
    return "".join(chr(int(k) - 7) for k in n.attrs["data-k"].split(","))


def plain_text(n):
    if isinstance(n, str):
        return n
    if n.tag in ("sub", "sup"):
        t = "".join(map(plain_text, n.children)).strip()
        table, mark = (SUB, "_") if n.tag == "sub" else (SUP, "^")
        # digits and signs have Unicode sub- and superscripts; anything else is written d_i or x^n
        return t.translate(table) if re.fullmatch(r"[0-9+\-−=()]+", t) else mark + (t if len(t) == 1 else "{" + t + "}")
    return "".join(map(plain_text, n.children))


def skip(n):
    c = n.cls
    return (
        n.tag in ("script", "style", "svg", "canvas", "nav", "footer", "figure", "input", "label", "img", "noscript", "template")
        or n.attrs.get("aria-hidden") == "true"
        or "visually-hidden" in c
        or (n.tag == "button" and "address" not in c)
        or any(k in c for k in ("toast", "imprint", "canon", "portrait"))
    )


class Page:
    def __init__(self, url):
        self.url = url

    def href(self, h):
        if h.startswith("mailto:"):
            return h
        return urljoin(SITE + self.url, h)

    def inline(self, n):
        if isinstance(n, str):
            return re.sub(r"\s+", " ", n)
        if skip(n):
            return ""
        if n.tag == "button" and "address" in n.cls:
            return email(n)
        if "math" in n.cls or n.tag in ("sub", "sup"):
            return re.sub(r"\s+", " ", plain_text(n))
        inner = "".join(self.inline(c) for c in n.children)
        t = inner.strip()
        if n.tag == "a":
            h = n.attrs.get("href", "")
            if not h or h.startswith("#") or not t:
                return inner
            return f"[{t}]({self.href(h)})"
        if n.tag in ("i", "em", "cite") and t:
            return inner.replace(t, f"*{t}*", 1)
        if n.tag in ("strong", "b") and t:
            return inner.replace(t, f"**{t}**", 1)
        if n.tag == "br":
            return "\n"
        if n.tag == "code" and t:
            return f"`{t}`"
        if any(k in n.cls for k in ("tav", "runin", "lead")) and t:
            # run-in labels sit apart by a margin on the page, not by a space
            return t + " "
        return inner

    def line(self, n):
        return re.sub(r"[ \t]+", " ", self.inline(n)).strip()

    def blocks(self, n, out, shift):
        for c in n.children:
            if isinstance(c, str):
                if c.strip():
                    out.append(re.sub(r"\s+", " ", c).strip())
                continue
            if skip(c):
                continue
            self.block(c, out, shift)

    def block(self, n, out, shift):
        c, v = n.cls, n.attrs.get("data-version")
        note = f" ({VERSION[v]})" if v in VERSION else ""
        if n.tag in ("h1", "h2", "h3", "h4"):
            t = self.line(n)
            t = PLAIN.get(t, t) if self.url == "/" else t
            out.append("#" * min(6, int(n.tag[1]) + shift) + " " + t + note)
        elif n.tag == "p" and "cv-contact" in c:
            parts = [self.line(x) for x in n.children if isinstance(x, Node) and not skip(x)]
            out.append("Contact: " + ", ".join(p for p in parts if p) + ".")
        elif n.tag == "p":
            t = self.line(n)
            if t:
                out.append(("Abstract: " if "abstract" in c else "") + t + note)
        elif n.tag == "pre":
            lang = "bibtex" if "bib" in c else ""
            out.append(("BibTeX:\n" if lang else "") + f"```{lang}\n{plain_text(n).strip()}\n```")
        elif n.tag in ("ul", "ol"):
            items = []
            for li in [x for x in n.children if isinstance(x, Node) and x.tag == "li"]:
                lv = li.attrs.get("data-version")
                items.append("- " + self.line(li) + (f" ({VERSION[lv]})" if lv in VERSION else ""))
            if items:
                out.append("\n".join(items))
        elif "instruments" in c:
            links = [self.inline(a) for a in n.find_all(is_("a"))]
            if links:
                out.append("Links: " + ", ".join(links) + ".")
        elif "cv-tools" in c:
            out.append(f"PDF: [academic edition]({SITE}/assets/pdf/Micaletto-CV.pdf), [industry edition]({SITE}/assets/pdf/Micaletto-CV-Industry.pdf).")
        elif "demo" in c and n.tag == "div":
            out.append(f"(An interactive demo runs here in the browser: {SITE + self.url})")
        elif "pair" in c:
            title = n.find(is_("span", "title")) if "prop" in c else None
            if title:
                # each paper gets its own heading, so the file divides cleanly by paper
                out.append("#" * (2 + shift) + " " + self.line(title).rstrip("."))
            self.pair(n, out, shift, note)
        else:
            self.blocks(n, out, shift)

    def pair(self, n, out, shift, note):
        kids = [x for x in n.children if isinstance(x, Node) and not skip(x)]
        asides = [x for x in kids if x.tag == "aside"]
        main = [x for x in kids if x.tag != "aside"]
        side = " ".join(self.line(p) for a in asides for p in a.find_all(is_("p"))) or " ".join(self.line(a) for a in asides)
        dated = any("date" in a.cls for a in asides)
        if "cv-org" in n.cls:
            name = self.line(main[0]) if main else ""
            out.append("#" * (3 + shift) + f" {name}, {side}{note}")
            return
        if "cv-role" in n.cls:
            out.append(f"{self.line(main[0])}; {side}{note}")
            return
        body = []
        for m in main:
            self.block(m, body, shift)
        side_ps = [self.line(p) for a in asides for p in a.find_all(is_("p"))]
        if any("cv-meta" in a.cls for a in asides) and body:
            # a paper on the CV: its year and its place on the site go beside its citation
            body[0] += " (" + ", ".join(side_ps) + ")"
            out.extend(body)
            return
        if dated and body:
            # a dated entry, such as a news item: the date goes first, any other margin note after
            extra = " (" + ", ".join(side_ps[1:]) + ")" if len(side_ps) > 1 else ""
            out.append(f"- {side_ps[0] if side_ps else side}: " + " ".join(body) + extra + note)
            return
        out.extend(b + (note if i == 0 else "") for i, b in enumerate(body))
        for a in asides:
            for p in a.find_all(is_("p")) or [a]:
                t = self.line(p)
                if t:
                    out.append("Note: " + t)


def page_markdown(site, url):
    root = parse(os.path.join(site, url.strip("/"), "index.html"))
    pg = Page(url)
    h1 = root.find(is_("h1"))
    title = pg.line(h1) if h1 else url
    out = [f"## {title}", f"URL: {SITE}{url}"]
    sub = root.find(is_("p", "subtitle"))
    if sub:
        out.append(pg.line(sub))
    main = root.find(is_("main"))
    body = []
    pg.blocks(main, body, 1)
    # the page's own h1 is already the section heading
    if body and h1 and body[0].lstrip("#").strip() == title:
        body = body[1:]
    out += body
    return title, "\n\n".join(out)


def meta(site, url, name):
    root = parse(os.path.join(site, url.strip("/"), "index.html"))
    m = root.find(lambda n: n.tag == "meta" and n.attrs.get("name") == name)
    return m.attrs.get("content", "") if m else ""


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else "_site"
    home = parse(os.path.join(site, "index.html"))
    pg = Page("/")
    projects = parse(os.path.join(site, "projects", "index.html"))
    project_urls = []
    for a in projects.find_all(is_("a", "open")):
        u = a.attrs["href"]
        if u.startswith("/projects/") and u not in project_urls:
            project_urls.append(u)
    order = ["/", "/cv/", "/publications/", "/projects/"] + project_urls
    order = [u for u in order if os.path.exists(os.path.join(site, u.strip("/"), "index.html"))]

    # ----- llms-full.txt -----
    full = [
        "# Giorgio Micaletto: the full text of giorgiomb.github.io",
        f"This file is the text of every page of {SITE}, in reading order and without the layout. "
        "It is generated from the pages each time the site is built.",
    ]
    for u in order:
        full.append(page_markdown(site, u)[1])
    with open(os.path.join(site, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(full).strip() + "\n")

    # ----- llms.txt -----
    sub = pg.line(home.find(is_("p", "subtitle")))
    opening = pg.line(home.find(is_("p", "opening")))
    addr = home.find(lambda n: n.tag == "button" and "address" in n.cls)
    pubs = parse(os.path.join(site, "publications", "index.html"))
    pp = Page("/publications/")
    lines = [
        "# Giorgio Micaletto",
        f"> {sub}. {opening}",
        "The site is set out as a small treatise, and its labels are stylistic. Each paper is listed as a "
        "numbered proposition, stated by its main result. Numbered plates (Tav. I, Tav. IV, …) are "
        "illustrations or interactive figures. On the home page, the postulates are research positions, "
        "the conjectures open problems, and the errata views the author has revised.",
        "## Pages",
    ]
    names = {"/": "About", "/cv/": "CV", "/publications/": "Publications", "/projects/": "Projects"}
    lines.append("\n".join(f"- [{names[u]}]({SITE}{u}): {meta(site, u, 'description')}" for u in order if u in names))
    lines.append("## Publications")
    items = []
    for art in pubs.find_all(is_("article", "prop")):
        st = art.find(is_("p", "statement"))
        cite = art.find(is_("p", "cite"))
        if not (st and cite):
            continue
        statement = re.sub(r"^Proposition [IVX]+\.\s*", "", pp.line(st))
        title = pp.line(cite.find(is_("span", "title"))).rstrip(".")
        rest = pp.line(cite).replace(pp.line(cite.find(is_("span", "title"))), "").strip()
        arxiv = next((a.attrs["href"] for a in art.find_all(is_("a")) if "arxiv.org" in a.attrs.get("href", "")), "")
        items.append(f"- [{title}]({arxiv}): {rest} {statement}")
    lines.append("\n".join(items))
    lines.append("## Projects")
    proj = []
    prj = Page("/projects/")
    for art in projects.find_all(is_("article", "problem")):
        h3, p, a = art.find(is_("h3")), art.find(is_("p")), art.find(is_("a", "open"))
        if h3 and a:
            proj.append(f"- [{prj.line(h3)}]({SITE}{a.attrs['href']}): {prj.line(p) if p else ''}")
    lines.append("\n".join(proj))
    lines.append("## Contact")
    contact = [f"- E-mail: {email(addr)}"] if addr else []
    corr = home.find(lambda n: n.tag == "h2" and pg.line(n) == "Correspondence")
    if corr:
        sib = corr.parent.children[corr.parent.children.index(corr) + 1 :]
        for s in sib:
            if isinstance(s, Node) and s.tag != "h2":
                for a in s.find_all(is_("a")):
                    h = a.attrs.get("href", "")
                    if h.startswith("http"):
                        contact.append(f"- {plain_text(a).strip()}: {h}")
                break
    lines.append("\n".join(contact))
    lines.append("## Optional")
    lines.append(
        f"- [Full text of the site]({SITE}/llms-full.txt): every page in Markdown, without the layout\n"
        f"- [CV, academic edition (PDF)]({SITE}/assets/pdf/Micaletto-CV.pdf)\n"
        f"- [CV, industry edition (PDF)]({SITE}/assets/pdf/Micaletto-CV-Industry.pdf)"
    )
    index = "\n\n".join(lines).strip() + "\n"
    # llm.txt, without the s, is a common guess; it serves the same index
    for name in ("llms.txt", "llm.txt"):
        with open(os.path.join(site, name), "w", encoding="utf-8") as f:
            f.write(index)
    print("wrote llms.txt, llm.txt and llms-full.txt for", len(order), "pages")


if __name__ == "__main__":
    main()
