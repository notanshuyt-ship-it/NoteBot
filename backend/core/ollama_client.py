from typing import Any, Dict, List, Optional
import httpx
from backend.config import settings
from backend.core.local_model_manager import _detect_ollama_binary
from backend.utils.logging import get_logger

logger = get_logger(__name__)


class OllamaError(RuntimeError):
    """Raised when the local Ollama service is unavailable or missing models."""


class LocalOllamaClient:
    """
    Strictly local Ollama HTTP client (127.0.0.1 / localhost only).
    Never connects to remote inference APIs or cloud models.
    """

    def __init__(self, base_url: Optional[str] = None) -> None:
        url = (base_url or settings.ollama_base_url).rstrip("/")
        if not (url.startswith("http://127.0.0.1") or url.startswith("http://localhost")):
            raise ValueError("Ollama client only permits localhost connections.")
        self.base_url = url

    async def get_status(self) -> Dict[str, Any]:
        installed = _detect_ollama_binary() is not None
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                models = [
                    {
                        "name": m.get("name", ""),
                        "size_bytes": m.get("size", 0),
                        "modified_at": m.get("modified_at", ""),
                    }
                    for m in data.get("models", [])
                ]
                return {
                    "ollama_installed": True,
                    "service_running": True,
                    "base_url": self.base_url,
                    "models": models,
                    "has_models": len(models) > 0,
                    "error": "" if models else "Ollama is running, but no local models are installed yet. Run e.g. 'ollama pull qwen2.5:3b'.",
                }
        except Exception as e:
            return {
                "ollama_installed": installed,
                "service_running": False,
                "base_url": self.base_url,
                "models": [],
                "has_models": False,
                "error": (
                    "Ollama is not installed on this computer. Install it from https://ollama.com/ and pull a local model."
                    if not installed
                    else f"Ollama service is not running at {self.base_url}. Start Ollama and try again."
                ),
            }

    async def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        num_ctx: int = 4096,
    ) -> str:
        status = await self.get_status()
        if not status["service_running"]:
            raise OllamaError(status["error"])
        available_names = [m["name"] for m in status["models"]]
        if not available_names:
            raise OllamaError(
                "No local Ollama models are installed. Please download a local model first (e.g., 'ollama pull qwen2.5:3b')."
            )
        if model not in available_names:
            raise OllamaError(
                f"Selected model '{model}' is not installed locally. Available local models: {', '.join(available_names)}"
            )

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": num_ctx,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data.get("message", {}).get("content", "").strip()
        except httpx.HTTPError as e:
            raise OllamaError(f"Local Ollama inference failed: {e}") from e


ollama_client = LocalOllamaClient()
