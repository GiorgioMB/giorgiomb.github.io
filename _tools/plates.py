#!/usr/bin/env python3
"""Number the project plates.

    python3 _tools/plates.py

The first plates are fixed, one or two to a page: Tav. I on the home page, II on the publications page,
III on the projects page, IV and V on the CV, and N on the 404. The projects follow, from Tav. VI, in the
order they appear on the projects page. This script writes those numbers into the projects page (its
captions and the tav-n anchors) and into the caption at the head of each project page, so adding,
removing or reordering a project needs no renumbering by hand. It changes nothing when the numbers
are already right. The deploy workflow runs it before each build. Only the standard library is used.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, "_pages", "projects.html")
PAGES = os.path.join(ROOT, "_projects")
FIRST = 6  # Tav. I to V are the fixed plates


def roman(n):
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def main():
    with open(LIST, encoding="utf-8") as f:
        listing = f.read()
    numbers, parts, last = {}, [], 0
    for k, m in enumerate(re.finditer(r'<article class="pair problem" id="tav-\d+">[\s\S]*?</article>', listing)):
        n = FIRST + k
        art = m.group(0)
        url = re.search(r'<a class="open" href="([^"]+)"', art).group(1)
        numbers[url] = n
        art = re.sub(r'id="tav-\d+"', f'id="tav-{n}"', art, count=1)
        art = re.sub(r'(<figcaption><span class="tav">)Tav\. [IVXLCDM]+(</span>)', rf"\g<1>Tav. {roman(n)}\g<2>", art)
        parts += [listing[last : m.start()], art]
        last = m.end()
    parts.append(listing[last:])
    changed = []
    new = "".join(parts)
    if new != listing:
        with open(LIST, "w", encoding="utf-8") as f:
            f.write(new)
        changed.append("_pages/projects.html")
    for name in sorted(os.listdir(PAGES)):
        path = os.path.join(PAGES, name)
        with open(path, encoding="utf-8") as f:
            page = f.read()
        url = re.search(r"^permalink:\s*(\S+)", page, re.M).group(1)
        if url not in numbers:
            print(f"note: {name} is not on the projects page, so its plate number was left as it is")
            continue
        head = re.search(r'<figure class="demo-fig">[\s\S]*?</figure>', page)
        if not head:
            continue
        fig = re.sub(r'(<span class="tav">)Tav\. [IVXLCDM]+(</span>)', rf"\g<1>Tav. {roman(numbers[url])}\g<2>", head.group(0))
        if fig != head.group(0):
            with open(path, "w", encoding="utf-8") as f:
                f.write(page[: head.start()] + fig + page[head.end() :])
            changed.append("_projects/" + name)
    print("plates:", ", ".join(f"{u} Tav. {roman(n)}" for u, n in numbers.items()))
    print("renumbered:", ", ".join(changed) if changed else "nothing")


if __name__ == "__main__":
    main()
