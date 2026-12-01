import socket
import threading
from dataclasses import dataclass, field
from typing import Any, List, Tuple
from backend.utils.helpers import utc_now_iso
from backend.utils.logging import get_logger

logger = get_logger(__name__)

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}


@dataclass
class OutboundAttempt:
    timestamp: str
    host: str
    port: int
    blocked: bool


class NetworkMonitor:
    """
    Offline verification monitor.
    Hooks socket.create_connection and socket.socket.connect when enabled
    to detect and block unexpected outbound network connections while permitting
    localhost communication (frontend <-> backend <-> local Ollama).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._enabled = False
        self._orig_create_connection = socket.create_connection
        self._orig_socket_connect = socket.socket.connect
        self.attempts: List[OutboundAttempt] = []

    @staticmethod
    def _is_local_host(host: Any) -> bool:
        if host is None:
            return True
        host_str = str(host).strip().lower()
        if host_str in LOCAL_HOSTS or host_str.startswith("127."):
            return True
        return False

    def enable(self) -> None:
        with self._lock:
            if self._enabled:
                return

            monitor = self
            orig_create = self._orig_create_connection
            orig_connect = self._orig_socket_connect

            def guarded_create_connection(address: Tuple[Any, int], *args: Any, **kwargs: Any):
                host, port = address[0], address[1]
                if not monitor._is_local_host(host):
                    attempt = OutboundAttempt(
                        timestamp=utc_now_iso(),
                        host=str(host),
                        port=int(port),
                        blocked=True,
                    )
                    monitor.attempts.append(attempt)
                    logger.warning(f"Offline Verification blocked outbound connection to {host}:{port}")
                    raise ConnectionRefusedError(
                        f"Offline Verification Mode blocked outbound connection to {host}:{port}"
                    )
                return orig_create(address, *args, **kwargs)

            def guarded_socket_connect(sock_self: socket.socket, address: Any):
                if isinstance(address, tuple) and len(address) >= 2:
                    host, port = address[0], address[1]
                    if not monitor._is_local_host(host):
                        attempt = OutboundAttempt(
                            timestamp=utc_now_iso(),
                            host=str(host),
                            port=int(port),
                            blocked=True,
                        )
                        monitor.attempts.append(attempt)
                        logger.warning(f"Offline Verification blocked socket.connect to {host}:{port}")
                        raise ConnectionRefusedError(
                            f"Offline Verification Mode blocked outbound connection to {host}:{port}"
                        )
                return orig_connect(sock_self, address)

            socket.create_connection = guarded_create_connection  # type: ignore[assignment]
            socket.socket.connect = guarded_socket_connect  # type: ignore[method-assign]
            self._enabled = True
            logger.info("Offline Verification Mode enabled (outbound non-local connections blocked).")

    def disable(self) -> None:
        with self._lock:
            if not self._enabled:
                return
            socket.create_connection = self._orig_create_connection  # type: ignore[assignment]
            socket.socket.connect = self._orig_socket_connect  # type: ignore[method-assign]
            self._enabled = False
            logger.info("Offline Verification Mode disabled.")

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def get_report(self) -> dict:
        return {
            "offline_verification_enabled": self._enabled,
            "blocked_attempts_count": len(self.attempts),
            "blocked_attempts": [
                {
                    "timestamp": a.timestamp,
                    "host": a.host,
                    "port": a.port,
                    "blocked": a.blocked,
                }
                for a in self.attempts[-50:]
            ],
        }


network_monitor = NetworkMonitor()
