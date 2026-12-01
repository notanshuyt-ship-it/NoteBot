from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Local Brain AI"
    host: str = "127.0.0.1"
    port: int = 8000

    # Local Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    default_ollama_model: str = "qwen2.5:3b"
    temperature: float = 0.1
    max_context_length: int = 4096

    # Local Embeddings
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    local_models_dir: Path = BASE_DIR / "local_models"

    # Storage paths
    data_dir: Path = BASE_DIR / "data"
    documents_dir: Path = BASE_DIR / "data" / "documents"
    database_dir: Path = BASE_DIR / "data" / "database"
    extracted_text_dir: Path = BASE_DIR / "data" / "extracted_text"
    backups_dir: Path = BASE_DIR / "data" / "backups"
    conversations_dir: Path = BASE_DIR / "data" / "conversations"

    # Retrieval & Chunking
    chunk_size: int = 650
    chunk_overlap: int = 120
    retrieval_top_k: int = 6
    relevance_threshold: float = 0.22
    semantic_weight: float = 0.65
    keyword_weight: float = 0.35

    # OCR
    ocr_engine: str = "rapidocr"
    ocr_language: str = "en"
    ocr_preprocess: bool = True
    ocr_confidence_threshold: float = 0.55
    ocr_manual_review: bool = True

    # Strict Mode & Security
    strict_knowledge_mode: bool = True
    offline_verification_mode: bool = True
    max_upload_size_mb: int = 100
    log_document_contents: bool = False

    @field_validator("host")
    @classmethod
    def validate_local_host(cls, v: str) -> str:
        if v not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("Server must bind to localhost (127.0.0.1) for local privacy.")
        return v

    @field_validator("ollama_base_url")
    @classmethod
    def validate_local_ollama(cls, v: str) -> str:
        lowered = v.lower().strip()
        if not (
            lowered.startswith("http://127.0.0.1:")
            or lowered.startswith("http://localhost:")
            or lowered == "http://127.0.0.1"
            or lowered == "http://localhost"
        ):
            raise ValueError("Ollama base URL must point to localhost (127.0.0.1 or localhost).")
        return v.rstrip("/")

    def ensure_directories(self) -> None:
        for path in (
            self.local_models_dir,
            self.data_dir,
            self.documents_dir,
            self.database_dir,
            self.extracted_text_dir,
            self.backups_dir,
            self.conversations_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
