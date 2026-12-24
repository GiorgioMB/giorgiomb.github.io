# giorgiomb.github.io

The website of Giorgio Micaletto, PhD student in Statistics at the University of Chicago.

## How it is built

The pages are plain HTML. The home, publications, projects and 404 pages are in `_pages/`, the
project pages in `_projects/` with their layout in `_layouts/treatise.liquid`, and the shared type,
styles and scripts in `assets/treatise/`. The three interactive demos keep their scripts in
`assets/js/`, and their data in `assets/json/`.

Every push to `main` is built with Jekyll and published to the `gh-pages` branch by the
"Deploy site" workflow.

Since the pages are plain HTML, Jekyll needs only three plugins: jekyll-link-attributes, which opens
external links in a new tab, jekyll-sitemap, and jekyll-terser, which minifies the scripts in `assets/js/`.
Pull requests to `main` are built the same way but not published, so a change to the build can be tried there.

## The CV

The CV is written once, in `_cv/main.tex`, with its `\ifindustry` switch. `_tools/cv.py` turns it into
the page at `/cv/` (`_pages/cv.html`, which carries both versions) and, with `--pdf`, compiles the
academic and industry PDFs into `assets/pdf/`. The deploy workflow runs it on every push, so editing
the `.tex` is enough.

## For crawlers

`robots.txt` allows everything and points to the sitemap. After each build, `_tools/llms.py` writes
`/llms.txt`, a short index, and `/llms-full.txt`, the text of every page without the layout; every
page names the latter in a `<link rel="alternate">` in its head, and the home and CV pages describe
their author in schema.org terms.

## Abstracts

`_tools/arxiv.py` refreshes the abstracts on the publications page (and so on the CV) from arXiv before
each build, and the deploy also runs once a week. Each abstract records the date of its text in
`data-as-of`; arXiv's abstract replaces it only when arXiv has a newer version. An abstract written in
by hand, dated that day, therefore stays until the new version is announced.

## Plates

Tav. I to V are fixed: the home page, the publications page, the projects page and the two on the CV;
the 404 has Tav. N. The projects are numbered from Tav. VI in the order they appear on the projects page,
by `_tools/plates.py`, which the deploy runs before each build. Add, remove or reorder a project on that
page and the numbers follow.

## Propositions

The papers are numbered from Proposition I in the order they appear on the publications page, by
`_tools/propositions.py`, which the deploy runs before each build. To add one, copy an article to where it
belongs on that page and give it a short name as its `id`, such as `id="min-cut"`; the script writes its
number, and the ids of its abstract and BibTeX. The number moves when a paper is added above, the name does
not, so mention a paper elsewhere with a link to its name, `<a href="/publications/#min-cut">Proposition II</a>`,
or `\href{/publications/\#min-cut}{\lk{Proposition II}}` in `_cv/main.tex`, and the number in it follows. A paper
without a name, a name used twice or a link to a missing one stops the build, and the live site stays as it was.

## Imprint

The imprint at the foot of the title page, "Chicago, MMXXVI", carries the year of the build. `_tools/imprint.py`
writes it before each build, and the weekly build turns it over in January.

## Portrait

The portrait beside the opening paragraph is an engraving after a photograph, made by `_tools/engrave.py`
from a head-and-shoulders photo on a plain wall: `python3 _tools/engrave.py photo.jpg` writes
`assets/treatise/portrait.svg` (the shadows in ink, for the light theme), `portrait-dark.svg` (the lights
in ink, for the dark theme) and `portrait.jpg` (the photo, for the schema.org description). The two SVGs
are CSS masks over the ink colour; after regenerating them, update their `?v=` fingerprints in
`treatise.min.css`. The script needs numpy and opencv-python and is not run by the deploy.
