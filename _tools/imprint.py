#!/usr/bin/env python3
"""Date the imprint on the title page.

    python3 _tools/imprint.py

The home page's title page ends with an imprint, "Chicago, MMXXVI": the place, and the year of the
build in Roman numerals. This script writes that year into _pages/about.html, and changes nothing
when it is already right. The deploy workflow runs it before each build, and since the site is also
rebuilt every Monday, the year turns over in the first week of January without a push. Only the
standard library is used.
"""
import datetime
import os
import re

from plates import roman

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "_pages", "about.html")


def main():
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    year = roman(datetime.datetime.now(datetime.timezone.utc).year)
    new, n = re.subn(r'(<p class="imprint">[^<]*, )[IVXLCDM]+(</p>)', rf"\g<1>{year}\g<2>", page)
    if n != 1:
        raise SystemExit("imprint: no imprint of the form <p class=\"imprint\">Place, MMXXVI</p> on the home page")
    if new != page:
        with open(PAGE, "w", encoding="utf-8") as f:
            f.write(new)
    print("imprint:", year, "(rewritten)" if new != page else "(already right)")


if __name__ == "__main__":
    main()
