mrbmulti — HTML Documentation System
===================================

OPEN THE WEBSITE

1. Extract the complete mrbmulti folder from the ZIP archive.
2. Open mrbmulti/index.html in a browser.
3. Use the left navigation, on-page headings, module directory or Search.

The website is static and designed to work without Internet access or
any running server. Keep the folders together so relative links work.

DIRECTORY GUIDE

index.html             Documentation home
search.html            Full-text document search
assets/                Shared responsive styling and browser scripts
docs/                  Generated HTML documents and module pages
sources/docs/          Unmodified original Markdown and HTML documents
manifest.json          Content counts and link conversion report
build_mrbmulti.py      Rebuild the generated HTML from the originals

ORIGINAL CONTENT

All 180 Markdown documents and 40 original HTML files from docs.zip are
preserved in sources/docs/. Source files named (2) are kept as separate,
labelled alternate copies. They have not been merged or silently treated
as newer versions. The 40 original HTML files are mainly placeholder
module pages; functional module landing pages are generated in docs/.

REBUILD AFTER EDITING SOURCE FILES

Install Python 3 and the Markdown converter once:
    python -m pip install "mistune>=3,<4"

Open a terminal in the mrbmulti folder and run:
    python build_mrbmulti.py

This regenerates site pages, navigation and the local search index while
leaving the source documents unchanged.

SITE FEATURES

Responsive desktop and mobile layout, section navigation, local full-text
search, light and dark themes, print layout, original-source links,
previous/next document links and keyboard navigation (/ for search).

Note: Some archive sources express different architectural versions or
contain starter material. They are presented as written, not reconciled.
