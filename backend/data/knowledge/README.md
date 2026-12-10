# AgriMind document library

The chat advisor can search and cite documents placed in this folder (extension guides, packages of
practices, advisories). Only the files listed in `sources.json` are used.

## Add documents
1. Copy the document here: PDF (with real text, not a scan), `.txt` or `.md`, in English, Hindi or Marathi.
2. Add an entry for it to `sources.json` (a JSON list; see `sources.example.json`):
   - `file`: the file name in this folder (no sub-folders)
   - `title`, `publisher`: required; shown to farmers in the **Sources** list of each cited answer
   - `language`: `en`, `hi` or `mr`
   - `url`, `licence_note`: where it came from and how you may use it (recommended)
3. From `backend/` with the venv active, run:
   ```
   python ml_training/build_knowledge_index.py
   ```
   The first run downloads the embedding model (about 470 MB, once). Later runs re-embed only files whose
   content changed. A running server uses the new index on its next search; no restart is needed.

## What gets skipped
- Files without a `sources.json` entry (a warning is printed).
- PDFs without extractable text (scans need OCR first; OCR is not part of AgriMind).
- Hindi/Marathi files whose text is mostly not Devanagari: PDFs typeset in legacy fonts (Kruti Dev and
  similar) extract as garbage. Supply a Unicode `.txt` or an OCR'd PDF instead.
- PDFs whose pages come out repeated (a malformed PDF that the reader misreads; page citations would be
  wrong). Convert it with poppler's `pdftotext -enc UTF-8 file.pdf file.txt` (Git for Windows includes it),
  list the `.txt` in `sources.json`, and keep the PDF's `url`: the form-feed page breaks keep the PDF's
  page numbers.
- Pages with fewer than 15 words (running headers, page numbers, captions, scanned pages that only carry a
  text header) give no passage; the rest of the file is indexed.

Old documents may recommend chemicals that have since been banned. AgriMind's answers name them with the
official status from the DPPQ&S list (see `app/ml/treatment_advisor/database.py`), so a document's age does
not reach the farmer unwarned; still prefer the newest edition of a document.

Also check before adding a document (the build cannot detect these):
- **Permission.** Record in `licence_note` how the publisher allows this use. Government PDFs are not
  automatically free to reuse.
- **Garbled Marathi/Hindi from Word-exported PDFs.** Some Unicode PDFs have a broken font map and extract
  as plausible-looking but wrong words (e.g. `वपक` for `पिक`). Read a page of extracted text first.

## Checking retrieval quality
Write `backend/data/knowledge_eval.jsonl` (about 20 questions with the expected file and page) and run
`python ml_training/eval_knowledge_base.py`; it reports hit@5 and MRR to tune `RAG_MIN_SCORE` and `RAG_TOP_K`.

The documents, the index (`data/knowledge_index/`) and the model weights are not committed to git
(size and copyright); `sources.json`, `sources.example.json` and this README are.
