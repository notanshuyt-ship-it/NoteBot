import socket
import pytest
from pathlib import Path
from backend.config import Settings
from backend.security.file_validation import FileValidationError, sanitize_filename, validate_upload
from backend.security.network_monitor import NetworkMonitor


def test_sanitize_filename_blocks_traversal():
    assert sanitize_filename("../../etc/passwd.txt") == "passwd.txt"
    assert sanitize_filename("C:\\Windows\\System32\\notes.pdf") == "notes.pdf"
    with pytest.raises(FileValidationError):
        sanitize_filename("..")


def test_validate_upload_rejects_spoofed_exe():
    with pytest.raises(FileValidationError):
        validate_upload("malware.exe", b"MZ\x90\x00", max_mb=10)
    with pytest.raises(FileValidationError):
        validate_upload("fake.pdf", b"NOT_A_PDF_HEADER", max_mb=10)


def test_validate_upload_accepts_valid_txt():
    name, ext = validate_upload("my notes (1).txt", b"Corrosion is a chemical process.", max_mb=10)
    assert name == "my notes _1_.txt"
    assert ext == ".txt"


def test_config_enforces_localhost_only():
    with pytest.raises(ValueError):
        Settings(host="0.0.0.0")
    with pytest.raises(ValueError):
        Settings(ollama_base_url="https://api.openai.com/v1")


def test_network_monitor_blocks_outbound():
    mon = NetworkMonitor()
    mon.enable()
    try:
        with pytest.raises(ConnectionRefusedError):
            socket.create_connection(("8.8.8.8", 53), timeout=1)
        report = mon.get_report()
        assert report["offline_verification_enabled"] is True
        assert report["blocked_attempts_count"] >= 1
    finally:
        mon.disable()
