import re
from pathlib import Path
from typing import Tuple

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".docx",
    ".txt",
    ".md",
    ".pptx",
    ".xlsx",
    ".csv",
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
TEXT_EXTENSIONS = {".txt", ".md", ".csv"}
OFFICE_ZIP_EXTENSIONS = {".docx", ".pptx", ".xlsx"}


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def sanitize_filename(filename: str) -> str:
    """Strip path traversal components and unsafe characters from a filename."""
    if not filename or not filename.strip():
        raise FileValidationError("Empty filename provided.")

    # Replace backslashes and take only the final component
    base = Path(filename.replace("\\", "/")).name
    if base in ("", ".", ".."):
        raise FileValidationError("Invalid filename.")

    # Keep alphanumeric, spaces, dots, hyphens, underscores
    sanitized = re.sub(r"[^A-Za-z0-9._\-\s]", "_", base).strip()
    sanitized = re.sub(r"\.{2,}", ".", sanitized)
    if not sanitized or sanitized.startswith("."):
        raise FileValidationError("Invalid filename after sanitization.")
    return sanitized


def ensure_safe_path(base_dir: Path, target_path: Path) -> Path:
    """Ensure target_path resolves strictly inside base_dir."""
    resolved_base = base_dir.resolve()
    resolved_target = target_path.resolve()
    if resolved_target != resolved_base and resolved_base not in resolved_target.parents:
        raise FileValidationError("Path traversal attempt detected.")
    return resolved_target


def validate_file_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    return ext


def validate_file_size(size_bytes: int, max_mb: int) -> None:
    if size_bytes <= 0:
        raise FileValidationError("Uploaded file is empty.")
    max_bytes = max_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise FileValidationError(
            f"File size ({size_bytes / (1024 * 1024):.2f} MB) exceeds limit of {max_mb} MB."
        )


def validate_magic_bytes(data: bytes, ext: str) -> None:
    """Basic header/magic-byte check to reject disguised executables or corrupt headers."""
    if len(data) == 0:
        raise FileValidationError("File content is empty.")

    if ext == ".pdf":
        if not data[:1024].lstrip().startswith(b"%PDF"):
            raise FileValidationError("Invalid PDF file signature.")
    elif ext == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise FileValidationError("Invalid PNG file signature.")
    elif ext in (".jpg", ".jpeg"):
        if not data.startswith(b"\xff\xd8\xff"):
            raise FileValidationError("Invalid JPEG file signature.")
    elif ext == ".webp":
        if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
            raise FileValidationError("Invalid WEBP file signature.")
    elif ext in OFFICE_ZIP_EXTENSIONS:
        if not data.startswith(b"PK\x03\x04"):
            raise FileValidationError(f"Invalid {ext} archive signature.")
    elif ext in TEXT_EXTENSIONS:
        # Reject null-byte binary files disguised as text
        if b"\x00" in data[:4096]:
            raise FileValidationError(f"Binary content detected in {ext} file.")


def validate_upload(filename: str, data: bytes, max_mb: int) -> Tuple[str, str]:
    """Run all upload validations and return (sanitized_filename, extension)."""
    sanitized = sanitize_filename(filename)
    ext = validate_file_extension(sanitized)
    validate_file_size(len(data), max_mb)
    validate_magic_bytes(data, ext)
    return sanitized, ext
