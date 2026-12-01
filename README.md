# LOCAL BRAIN AI
### Your Knowledge. Your Computer. Your AI.

A 100% offline, privacy-first personal knowledge assistant built with **FastAPI**, **React + TypeScript + Tailwind CSS**, **SQLite + FTS5**, **ChromaDB**, **Sentence Transformers**, **RapidOCR (PaddleOCR ONNX) + OpenCV**, and **Ollama**.

---

## Key Guarantees
- **Zero External AI APIs**: No OpenAI, Gemini, Claude, Groq, or cloud inference APIs.
- **100% Offline Operation**: Works with the internet disconnected after initial model setup. Includes an active **Offline Verification Mode** that blocks and logs any unexpected non-localhost outbound socket connections.
- **Strict Knowledge Mode**: Answers ONLY using retrieved evidence from your uploaded documents. If information is missing, it responds: `"I couldn't find this information in your uploaded documents."`
- **Full Citations**: Every factual answer cites document names, page numbers, sections, and supporting passages.

---

## Requirements
- **Windows 10/11**
- **Python 3.11 or 3.12**
- **Node.js 20+**
- **Ollama** (https://ollama.com/) with at least one local model pulled:
  - Lightweight (~1.1 GB): `ollama pull qwen2.5:1.5b`
  - Balanced (~1.9 GB, recommended for 16 GB RAM): `ollama pull qwen2.5:3b`
  - High-performance (~4.7 GB): `ollama pull qwen2.5:7b`

---

## Installation (Windows)
1. Run `scripts\setup_windows.bat` to create the Python virtual environment, install dependencies, cache the local embedding model (`BAAI/bge-small-en-v1.5`), and build the frontend.
2. Install **Ollama** and pull a local model (e.g. `ollama pull qwen2.5:3b`).
3. Run `scripts\start.bat` to start the local server (`http://127.0.0.1:8000`) and open the app in your browser.
4. Run `scripts\stop.bat` to stop the server cleanly.

---

## Features
- **Document Upload Center**: Drag-and-drop multi-file upload for `PDF` (native & scanned), `JPG/JPEG/PNG/WEBP`, `DOCX`, `PPTX`, `XLSX`, `CSV`, `TXT`, `MD`.
- **Advanced Image & Handwriting OCR**: OpenCV perspective correction, deskewing, shadow removal, multi-page splitting, RapidOCR printed text recognition, optional local TrOCR handwriting recognition, confidence scoring, and manual OCR correction + re-indexing.
- **Knowledge Collections**: Organize documents into isolated collections (e.g., Physics, Chemistry, History) with retrieval-time collection isolation.
- **Hybrid Search**: Combines local semantic vector search (ChromaDB) and keyword search (SQLite FTS5) with highlighted excerpts.
- **Backup & Restore**: Create and restore local `.zip` backups from the Settings page.
