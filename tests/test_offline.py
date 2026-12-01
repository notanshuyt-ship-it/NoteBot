from pathlib import Path
from backend.config import BASE_DIR
from backend.security.network_monitor import network_monitor


def test_no_external_ai_apis_or_cdns_in_codebase():
    forbidden_strings = [
        "api.openai.com",
        "generativelanguage.googleapis.com",
        "api.anthropic.com",
        "api.groq.com",
        "api-inference.huggingface.co",
    ]
    for py_file in (BASE_DIR / "backend").rglob("*.py"):
        content = py_file.read_text(encoding="utf-8", errors="ignore").lower()
        for bad in forbidden_strings:
            assert bad not in content, f"Forbidden external API reference '{bad}' found in {py_file}"

    dist_html = BASE_DIR / "frontend" / "dist" / "index.html"
    if dist_html.exists():
        html = dist_html.read_text(encoding="utf-8", errors="ignore").lower()
        assert "https://" not in html and "http://" not in html, "Remote CDN/font URL found in built index.html"


def test_offline_verification_mode_active_with_local_embeddings(tmp_path):
    from backend.database.vector_store import LocalVectorStore

    network_monitor.enable()
    try:
        vs = LocalVectorStore(persist_dir=tmp_path / "chroma_offline")
        embs = vs.embed_texts(["Offline local embedding test"])
        assert len(embs) == 1
        assert len(embs[0]) > 100
        assert network_monitor.get_report()["blocked_attempts_count"] == 0
    finally:
        network_monitor.disable()
