"""Provider-neutral bounded requests; verified TLS, no proxy, no redirect, no secret logs."""

import json
import time
import urllib.error
import urllib.request

from adaptive_rag.annotation.llm import NoRedirect
from adaptive_rag.annotation32.config import Config


class ApiError(Exception):
    def __init__(self, status=None, retry_after=0):
        self.status, self.retry_after = status, retry_after
        super().__init__(f"API request failed (HTTP {status or 'unavailable'}; response omitted)")


def http_json(config: Config, route: str, payload=None):
    config.validate()
    if route not in ("models", "chat/completions"):
        raise ValueError("Unsupported API route")
    headers = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"}
    if config.api_key:
        headers["Authorization"] = "Bearer " + config.api_key
    request = urllib.request.Request(
        config.base_url + "/" + route,
        headers=headers,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None,
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=config.timeout) as response:
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise ApiError()
            result = json.loads(raw.decode("utf-8", errors="strict"))
            if not isinstance(result, dict):
                raise ApiError()
            return result
    except urllib.error.HTTPError as exc:
        try:
            wait = min(max(float(exc.headers.get("Retry-After", 0)), 0), 30)
        except (ValueError, TypeError):
            wait = 0
        raise ApiError(exc.code, wait) from None
    except (OSError, ValueError, UnicodeError):
        raise ApiError() from None


def call(config: Config, route: str, payload=None, transport=http_json, sleep=time.sleep):
    for attempt in range(config.max_retries + 1):
        try:
            return transport(config, route, payload)
        except ApiError as exc:
            if (
                exc.status is not None
                and exc.status != 429
                and exc.status < 500
                or attempt == config.max_retries
            ):
                raise
            sleep(max(exc.retry_after, min(2**attempt, 8)))
    raise RuntimeError("Unreachable")
