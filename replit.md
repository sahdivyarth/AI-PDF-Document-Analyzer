# AI PDF Document Analyzer

A professional, full-featured AI-powered PDF Document Analyzer built with Python and Streamlit.

## Run & Operate

- `cd pdf-analyzer && streamlit run app.py --server.port 5000` — run the app (via "Start application" workflow)
- Default admin login: **admin / admin123**

## Stack

- **Python** + **Streamlit** — web framework
- **PyMuPDF (fitz)** — PDF reading, page rendering, text extraction
- **pytesseract + OpenCV** — OCR for scanned PDFs
- **OpenAI GPT-4o-mini** — AI features (summary, QA, translation, classification, extraction)
- **python-docx + ReportLab** — DOCX and PDF export
- **SQLite** — database for users, documents, activity logs

## Where things live

- `pdf-analyzer/app.py` — main Streamlit entry point
- `pdf-analyzer/modules/` — feature modules
  - `auth.py` — login / register / session
  - `database.py` — SQLite schema and queries
  - `pdf_reader.py` — upload, render, search
  - `ocr.py` — OCR with tesseract + OpenCV preprocessing
  - `ai_analysis.py` — classify, summarize, Q&A chat
  - `translation.py` — multilingual translation
  - `extraction.py` — NER + regex info extraction
  - `comparison.py` — side-by-side PDF diff
  - `export_utils.py` — TXT / JSON / DOCX / PDF export
  - `admin.py` — admin dashboard
- `pdf-analyzer/uploads/` — uploaded PDF files
- `pdf-analyzer/exports/` — exported files
- `pdf-analyzer/data/app.db` — SQLite database

## Features

1. **Upload PDF** — single or multiple, progress indicator
2. **PDF Reader** — page viewer, zoom, text search
3. **OCR** — scanned PDF extraction via Tesseract + OpenCV
4. **AI Translation** — 12+ languages including English ↔ Hindi
5. **Document Analysis** — type classification, metadata, statistics
6. **AI Summary** — executive summary, key points, dates, names, action items
7. **Q&A Chat** — conversational interface with document context
8. **Info Extraction** — names, emails, phones, dates, organizations, tables
9. **PDF Comparison** — similarity score, diff view, AI analysis, side-by-side preview
10. **Export** — PDF, DOCX, TXT, JSON
11. **Admin Dashboard** — user management, documents, stats, activity logs

## User preferences

_Populate as you build — explicit user instructions worth remembering across sessions._

## Gotchas

- OCR requires Tesseract system package (installed via Nix) + pytesseract Python package
- OpenAI API key must be set as `OPENAI_API_KEY` secret
- Large PDFs are truncated to 12,000 chars for AI processing
- The app uses SQLite stored at `pdf-analyzer/data/app.db`
