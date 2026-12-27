"""Bounded local/LAN requests; exact endpoint, no proxies/redirects/secret diagnostics."""

import errno
import http.client
import json
import math
import socket
import time
import urllib.error
import urllib.request

from adaptive_rag.annotation.llm import NoRedirect
from adaptive_rag.annotation32.config import Config

HTTP_CODES = {
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    429: "rate_limited",
    500: "server_error",
    503: "service_unavailable",
}


class ApiError(Exception):
    def __init__(self, status=None, retry_after=0, code=None):
        self.status, self.retry_after = status, retry_after
        self.code = code or HTTP_CODES.get(
            status, "connection_unavailable" if status is None else "http_error"
        )
        super().__init__(
            f"API request failed: {self.code}; HTTP {status or 'unavailable'}; response omitted"
        )


def network_code(exc):
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, http.client.RemoteDisconnected):
        return "remote_disconnected"
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return "connection_timeout"
    if getattr(reason, "errno", None) == errno.ECONNREFUSED:
        return "connection_refused"
    if getattr(reason, "errno", None) in (errno.ENETUNREACH, errno.EHOSTUNREACH):
        return "network_unreachable"
    return "connection_unavailable"


def http_error_code(status, raw):
    # Inspect bounded server errors for classification, never return or log raw body.
    text = raw.decode("utf-8", errors="replace").lower()
    if any(
        s in text for s in ("context length", "context_length", "maximum context", "context window")
    ):
        return "context_length_exceeded"
    if "model" in text and any(s in text for s in ("not loaded", "not_loaded", "no model loaded")):
        return "model_not_loaded"
    if "model" in text and any(s in text for s in ("not found", "not_found", "does not exist")):
        return "model_not_found"
    return HTTP_CODES.get(status, "http_error")


def connect_socket(config, address, timeout, source_address=None):
    """Bind only this socket to an explicit interface; no route edits or fallback."""
    parsed = urllib.parse.urlsplit(config.url("models"))
    if address != (parsed.hostname, parsed.port or 80):
        raise ValueError("Socket destination differs from the configured endpoint")
    if not config.network_interface:
        return socket.create_connection(address, timeout=timeout, source_address=source_address)
    if not hasattr(socket, "SO_BINDTODEVICE"):
        raise OSError("Interface binding unavailable on this platform")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(timeout)
        sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_BINDTODEVICE,
            config.network_interface.encode("ascii") + b"\0",
        )
        if source_address:
            sock.bind(source_address)
        sock.connect(address)
        return sock
    except BaseException:
        sock.close()
        raise


class InterfaceHTTPHandler(urllib.request.HTTPHandler):
    def __init__(self, config):
        super().__init__()
        self.config = config

    def http_open(self, request):
        config = self.config

        class Connection(http.client.HTTPConnection):
            def connect(self):
                if self._tunnel_host:
                    raise ValueError("HTTP tunneling is disabled")
                self.sock = connect_socket(
                    config, (self.host, self.port), self.timeout, self.source_address
                )

        return self.do_open(Connection, request)


def http_json(config: Config, route: str, payload=None):
    url = config.url(route)
    headers = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"}
    if config.api_key:
        headers["Authorization"] = "Bearer " + config.api_key
    request = urllib.request.Request(
        url,
        headers=headers,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None,
    )
    handlers = [urllib.request.ProxyHandler({}), NoRedirect()]
    if config.network_interface:
        handlers.append(InterfaceHTTPHandler(config))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(request, timeout=config.timeout) as response:
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise ApiError(code="response_too_large")
            text = raw.decode("utf-8", errors="strict")
            if config.api_key and config.api_key in text:
                raise ApiError(code="secret_echo_rejected")
            result = json.loads(text)
            if not isinstance(result, dict):
                raise ApiError(code="invalid_json")
            return result
    except urllib.error.HTTPError as exc:
        try:
            wait = float(exc.headers.get("Retry-After", 0))
            wait = min(max(wait, 0), 30) if math.isfinite(wait) else 0
        except (ValueError, TypeError):
            wait = 0
        raise ApiError(exc.code, wait, http_error_code(exc.code, exc.read(8192))) from None
    except UnicodeError:
        raise ApiError(code="invalid_utf8") from None
    except json.JSONDecodeError:
        raise ApiError(code="invalid_json") from None
    except OSError as exc:
        raise ApiError(code=network_code(exc)) from None
    except ValueError:
        raise ApiError(code="redirect_or_invalid_request") from None


def call(config: Config, route: str, payload=None, transport=http_json, sleep=time.sleep):
    for attempt in range(config.max_retries + 1):
        try:
            return transport(config, route, payload)
        except ApiError as exc:
            retryable = (
                exc.status == 429
                or exc.status is not None
                and exc.status >= 500
                or exc.code
                in (
                    "connection_unavailable",
                    "connection_timeout",
                    "connection_refused",
                    "network_unreachable",
                    "remote_disconnected",
                    "invalid_json",
                    "invalid_utf8",
                )
            )
            if not retryable or attempt == config.max_retries:
                raise
            sleep(max(exc.retry_after, min(2**attempt, 8)))
    raise RuntimeError("Unreachable")
