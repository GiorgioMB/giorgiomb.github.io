#!/usr/bin/env python3
"""Number the propositions.

    python3 _tools/propositions.py

Each paper on the publications page is a proposition, numbered from I in the order of the page. The
number moves when a paper is added above; the id of the article, a short name such as "min-cut", does
not, and is what the rest of the site links to. This script writes the numbers into the publications
page, and into every link to a proposition whose text is its number:

    <a href="/publications/#min-cut">Proposition II</a>             in _pages/ and _projects/
    \\href{/publications/\\#min-cut}{\\lk{Proposition II}}             in _cv/main.tex

so adding, removing or reordering a paper needs no renumbering by hand. It also names the abstract and
the BibTeX of each paper after its id, for the buttons that open them. It changes nothing when all is
already right, and stops the build if a paper has no name, if two share one, or if a link names a paper
that is not there. The deploy workflow runs it before each build, ahead of cv.py, which copies the
numbers into the CV page. Only the standard library is used.
"""
import os
import re

from plates import roman

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join("_pages", "publications.html")
GENERATED = os.path.join("_pages", "cv.html")  # written by cv.py from the pages below

ARTICLE = re.compile(r'<article class="pair prop"([^>]*)>([\s\S]*?)</article>')
NUMBER = r"Proposition [IVXLCDM]+"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def number_list(page):
    """The publications page with its papers numbered in order, and the number of each paper by name."""
    numbers = {}

    def one(m):
        attrs, art = m.groups()
        title = re.search(r'<span class="title">([\s\S]*?)</span>', art)
        title = title.group(1).strip() if title else "untitled"
        name = re.search(r'\bid="([^"]*)"', attrs)
        name = name.group(1) if name else ""
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
            raise SystemExit(f'propositions: "{title}" needs a short name as its id, such as id="min-cut"')
        if name in numbers:
            raise SystemExit(f'propositions: two papers have id="{name}"; the second is "{title}"')
        numbers[name] = f"Proposition {roman(len(numbers) + 1)}"
        art, n = re.subn(r'(<p class="statement">)(?:<span class="tav">[^<]*</span>)?', rf'\g<1><span class="tav">{numbers[name]}.</span>', art, count=1)
        if not n:
            raise SystemExit(f'propositions: "{title}" has no <p class="statement">')
        for cls, label, prefix in (("abstract", "Abstract", "abs"), ("bib", "BibTeX", "bib")):
            art = re.sub(rf'(<(?:p|pre) class="{cls}" id=")[^"]*"', rf'\g<1>{prefix}-{name}"', art)
            art = re.sub(rf'(aria-controls=")[^"]*(">{label}</button>)', rf"\g<1>{prefix}-{name}\g<2>", art)
        return f'<article class="pair prop"{attrs}>{art}</article>'

    return ARTICLE.sub(one, page), numbers


def number_links(path, text, numbers):
    """The text with every link to a proposition showing its number."""
    if path.endswith(".tex"):
        link = re.compile(r"(\\href\{/publications/\\#)([^}]+)(\}\{(?:\\lk\{)?)([^{}]*)")
    else:
        here = "(?:/publications/)?" if path == LIST else "/publications/"
        link = re.compile(rf'(<a href="{here}#)([^"]+)(">)([^<]*)')

    def one(m):
        head, name, mid, shown = m.groups()
        if name not in numbers:
            raise SystemExit(f"propositions: {path} links to /publications/#{name}, but no paper has that id")
        return head + name + mid + (numbers[name] if re.fullmatch(NUMBER, shown) else shown)

    new = link.sub(one, text)
    loose = re.findall(NUMBER, re.sub(r'<span class="tav">[^<]*</span>', "", link.sub("", new)))
    for number in loose:
        print(f"note: {path} has {number} as plain text, which will not follow the paper; make it a link")
    return new


def main():
    page, numbers = number_list(read(LIST))
    paths = [os.path.join(d, n) for d in ("_pages", "_projects") for n in sorted(os.listdir(os.path.join(ROOT, d))) if n.endswith(".html")]
    paths = [p for p in paths if p != GENERATED] + [os.path.join("_cv", "main.tex")]
    # every file is worked out before any is written, so an error leaves the site as it was
    new = {p: number_links(p, page if p == LIST else read(p), numbers) for p in paths}
    changed = [p for p in paths if new[p] != read(p)]
    for p in changed:
        with open(os.path.join(ROOT, p), "w", encoding="utf-8") as f:
            f.write(new[p])
    print("propositions:", ", ".join(f"#{name} {n.split()[1]}" for name, n in numbers.items()))
    print("renumbered:", ", ".join(changed) if changed else "nothing")


if __name__ == "__main__":
    main()
