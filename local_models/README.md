# Local Models Directory

All AI models used by **Local Brain AI** run 100% locally on your computer.

## 1. Local LLM (via Ollama)
Install Ollama from https://ollama.com/ and pull a model suited to your hardware:
- **Lightweight** (4-8 GB RAM): `ollama pull qwen2.5:1.5b`
- **Balanced** (16 GB RAM, CPU/iGPU): `ollama pull qwen2.5:3b`
- **High-performance** (16+ GB RAM / dedicated GPU): `ollama pull qwen2.5:7b`

## 2. Local Embeddings (Sentence Transformers)
Default: `BAAI/bge-small-en-v1.5` (or `all-MiniLM-L6-v2`).
During initial setup, download the model into `local_models/embeddings/` so it runs 100% offline with `local_files_only=True`.

## 3. Local OCR
- **Printed text**: `rapidocr-onnxruntime` (PaddleOCR ONNX models bundled locally).
- **Handwriting (optional)**: Download `microsoft/trocr-base-handwritten` into `local_models/trocr-base-handwritten/` for dedicated offline handwriting recognition.
