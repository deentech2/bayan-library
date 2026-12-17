# build tools

Scripts that produced this site. They run in this order:

1. `verses.py` — aligns every ﴿…﴾ span in the OCR text against the Tanzil Uthmani Quran and reports matches/flags.
2. `book.py` — same pass, final threshold 0.82, writes `pages_fixed.json` and `verse_report.json`.
3. `mkbook.py` — assembles chapters, paragraphs, verse spans and footnotes into `book.json`.
4. `site.py` — generates every HTML page, `data/search-index.json` and the cover SVGs.
5. `fonts.py` — fetches the 22 Arabic families from Google Fonts as arabic-subset woff2.

Inputs not in this folder: the source PDF, the 300 dpi page renders, and the Waraqa OCR JSONL.
Canonical Quran text comes from tanzil.net (`quran-uthmani.txt` + `quran-data.xml`).

`short_titles.json` holds the TOC titles, keyed by chapter number.
