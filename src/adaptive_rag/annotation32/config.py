"""Environment/.env configuration without printing or persisting credentials."""

import ipaddress
import math
import os
import re
import urllib.parse
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Config:
    mode: str = "local"
    base_url: str = "http://127.0.0.1:1234/v1"
    model: str = ""
    model_revision: str = ""
    temperature: float = 0
    timeout: float = 120
    max_retries: int = 3
    max_concurrency: int = 2
    max_tokens: int = 1000
    output_mode: str = "auto"
    input_price: float | None = None
    output_price: float | None = None
    remote_data_approved: bool = False
    remote_terms_reviewed: bool = False
    api_key: str = field(default="", repr=False, compare=False)

    def public(self):
        return {k: v for k, v in asdict(self).items() if k != "api_key"}

    def validate(self):
        if self.api_key and any(
            self.api_key in v for v in (self.base_url, self.model, self.model_revision)
        ):
            raise ValueError("Credentials must not appear in public configuration fields")
        u = urllib.parse.urlsplit(self.base_url)
        if (
            u.username
            or u.password
            or u.query
            or u.fragment
            or not u.hostname
            or not u.path.rstrip("/").endswith("/v1")
        ):
            raise ValueError("Invalid OPENAI_BASE_URL (credentials/query/fragment forbidden)")
        try:
            loopback = ipaddress.ip_address(u.hostname).is_loopback
        except ValueError:
            loopback = False
        if self.mode == "local":
            if u.scheme != "http" or not loopback:
                raise ValueError("Local mode requires a literal HTTP loopback endpoint")
        elif self.mode == "remote":
            if u.scheme != "https" or loopback or not self.api_key:
                raise ValueError(
                    "Remote mode requires explicit HTTPS endpoint and a configured key"
                )
            if not self.remote_data_approved or not self.remote_terms_reviewed:
                raise ValueError(
                    "Remote transfer requires corpus-license and provider-terms review"
                )
        else:
            raise ValueError("OPENAI_MODE must be local or remote")
        if (
            not math.isfinite(self.timeout)
            or not 0 < self.timeout <= 600
            or not math.isfinite(self.temperature)
            or not 0 <= self.temperature <= 2
            or not 0 <= self.max_retries <= 5
            or not 1 <= self.max_concurrency <= 2
            or not 1 <= self.max_tokens <= 8192
            or self.output_mode not in ("auto", "schema", "validated_json")
        ):
            raise ValueError("Invalid generation/timeout/concurrency parameters")
        if any(
            v is not None and (not math.isfinite(v) or v < 0)
            for v in (self.input_price, self.output_price)
        ):
            raise ValueError("Prices must be finite nonnegative numbers or empty")
        return self


def load_config(env_file: Path = Path(".env"), environ=None) -> Config:
    values = {}
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.fullmatch(r"(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*)", line)
            if not match:
                raise ValueError("Invalid .env syntax (values are never echoed)")
            key, value = match.groups()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key] = value
    values.update(os.environ if environ is None else environ)

    def get(name, default=""):
        return values.get("OPENAI_" + name, default)

    try:
        return Config(
            mode=get("MODE", "local"),
            base_url=get("BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/"),
            model=get("MODEL"),
            model_revision=get("MODEL_REVISION"),
            temperature=float(get("TEMPERATURE", "0")),
            timeout=float(get("TIMEOUT", "120")),
            max_retries=int(get("MAX_RETRIES", "3")),
            max_concurrency=int(get("MAX_CONCURRENCY", "2")),
            max_tokens=int(get("MAX_TOKENS", "1000")),
            output_mode=get("OUTPUT_MODE", "auto"),
            input_price=float(get("INPUT_PRICE_PER_MILLION"))
            if get("INPUT_PRICE_PER_MILLION")
            else None,
            output_price=float(get("OUTPUT_PRICE_PER_MILLION"))
            if get("OUTPUT_PRICE_PER_MILLION")
            else None,
            remote_data_approved=values.get("REMOTE_DATA_TRANSFER_APPROVED", "false").lower()
            == "true",
            remote_terms_reviewed=values.get("REMOTE_TERMS_REVIEWED", "false").lower() == "true",
            api_key=get("API_KEY"),
        ).validate()
    except (ValueError, OverflowError):
        raise ValueError(
            "Invalid annotation API configuration; check .env fields (secret omitted)"
        ) from None
