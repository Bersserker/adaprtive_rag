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
    max_concurrency: int = 1
    max_tokens: int = 512
    output_mode: str = "auto"
    input_price: float | None = None
    output_price: float | None = None
    remote_data_approved: bool = False
    remote_terms_reviewed: bool = False
    allowed_host: str = ""
    allowed_port: int = 0
    network_interface: str = ""
    provider: str = "lmstudio"
    quantization: str = "unknown"
    studio_version: str = "unknown"
    api_key: str = field(default="", repr=False, compare=False)

    def public(self):
        data = {k: v for k, v in asdict(self).items() if k != "api_key"}
        if self.api_key:
            data = {
                k: v.replace(self.api_key, "<redacted>") if isinstance(v, str) else v
                for k, v in data.items()
            }
        return data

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
            or u.path.rstrip("/") != "/v1"
        ):
            raise ValueError("Invalid OPENAI_BASE_URL (credentials/query/fragment forbidden)")
        try:
            loopback = ipaddress.ip_address(u.hostname).is_loopback
        except ValueError:
            loopback = u.hostname == "localhost"
        if self.mode == "local":
            if u.scheme != "http" or not loopback:
                raise ValueError("Local mode requires HTTP localhost or a loopback endpoint")
        elif self.mode == "lan":
            try:
                address = ipaddress.IPv4Address(u.hostname)
                private = any(
                    address in ipaddress.IPv4Network(net)
                    for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
                )
                port = u.port
            except (ValueError, TypeError):
                raise ValueError("LAN requires an explicit RFC1918 IPv4 and port") from None
            if (
                u.scheme != "http"
                or not private
                or str(address) != self.allowed_host
                or port is None
                or port != self.allowed_port
                or not 1 <= port <= 65535
            ):
                raise ValueError(
                    "LAN endpoint must exactly match LLM_ALLOWED_HOST and LLM_ALLOWED_PORT"
                )
        else:
            raise ValueError("Only local and explicitly allowlisted LAN modes are permitted")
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
        if self.network_interface and (
            self.mode != "lan"
            or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}", self.network_interface)
            or self.api_key
            and self.api_key in self.network_interface
        ):
            raise ValueError("Network interface requires LAN mode and a valid interface name")
        if any(
            v is not None and (not math.isfinite(v) or v < 0)
            for v in (self.input_price, self.output_price)
        ):
            raise ValueError("Prices must be finite nonnegative numbers or empty")
        return self

    def url(self, route: str) -> str:
        self.validate()
        if route not in ("models", "chat/completions"):
            raise ValueError("Unsupported API route")
        u = urllib.parse.urlsplit(self.base_url)
        # Do not resolve localhost through DNS/hosts to a potentially non-loopback target.
        if u.hostname == "localhost":
            netloc = "127.0.0.1" + (f":{u.port}" if u.port is not None else "")
            base = urllib.parse.urlunsplit((u.scheme, netloc, u.path.rstrip("/"), "", ""))
        else:
            base = self.base_url.rstrip("/")
        return base + "/" + route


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
            mode=values.get("LLM_CONNECTION_MODE", get("MODE", "local")),
            base_url=get("BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/"),
            model=get("MODEL"),
            model_revision=get("MODEL_REVISION"),
            temperature=float(get("TEMPERATURE", "0")),
            timeout=float(get("TIMEOUT", "120")),
            max_retries=int(get("MAX_RETRIES", "3")),
            max_concurrency=int(get("MAX_CONCURRENCY", "1")),
            max_tokens=int(get("MAX_TOKENS", "512")),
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
            allowed_host=values.get("LLM_ALLOWED_HOST", ""),
            allowed_port=int(values.get("LLM_ALLOWED_PORT", "0")),
            network_interface=values.get("LLM_NETWORK_INTERFACE", ""),
            provider=values.get("LLM_PROVIDER", "lmstudio"),
            quantization=values.get("LLM_QUANTIZATION", "unknown") or "unknown",
            studio_version=values.get("LLM_STUDIO_VERSION", "unknown") or "unknown",
            api_key=get("API_KEY"),
        ).validate()
    except (ValueError, OverflowError):
        raise ValueError(
            "Invalid annotation API configuration; check .env fields (secret omitted)"
        ) from None
