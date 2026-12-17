# build tools

Pipeline per book (resumable):
1. `advance.py <csv_index> <seconds>` — fetch → render (200 dpi) → OCR (waraqa) → merge → verse fix → chapters → book.json. Safe to interrupt; state lives in work/<id>/state.json.
2. `pipeline.py` — the stages it calls (fetch/render/ocr/merge/verses/chapters/make_book) plus the chapter-detection chain and the plausibility gate.
3. `site_multi.py` — emits the whole site from every publishable work/*/book.json: landing grid, per-book TOC and chapter pages, combined search index, texts for snippets, review page.
4. `mkbook.py` — the original single-book assembler (kept for reference).
5. `fonts.py` — fetches the 22 Arabic families as arabic-subset woff2 from Google Fonts.
6. `style.css`, `app.js` — the shell (reader, search, favourites, auto-scroll, print).

Canonical Quran text: tanzil.net `quran-uthmani.txt` + `quran-data.xml`.
Verse rule: try the printed reference, then the whole sura, then the whole Quran by content; accept at ≥82% character alignment; flag reference mismatches and unmatched spans instead of guessing.
