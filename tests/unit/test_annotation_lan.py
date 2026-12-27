import errno
import io
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path
from urllib.error import HTTPError

import pytest

from adaptive_rag.annotation32.api import ApiError, http_json, network_code
from adaptive_rag.annotation32.common import save_json
from adaptive_rag.annotation32.config import Config, load_config
from adaptive_rag.annotation32.lan import TYPES, check, select, smoke, summarize
from adaptive_rag.data.io import file_hash, read_json


@pytest.fixture
def config():
    return Config(
        mode="lan",
        base_url="http://192.168.50.2:1234/v1",
        model="google/gemma-4-e4b",
        allowed_host="192.168.50.2",
        allowed_port=1234,
        max_retries=1,
    )


@pytest.fixture
def package(tmp_path):
    package = tmp_path / "package"
    rows = []
    mapping = []
    for t, kind in enumerate(TYPES):
        for i in range(3):
            key = f"item-{t}-{i}"
            rows.append(
                {
                    "item_id": key,
                    "query_id": f"q-{t}",
                    "chunk_id": f"c-{t}-{i}",
                    "query_text": "What is the flag?",
                    "chunk_text": "Use --enable. Символ ✅.",
                    "section_path": ["Section"],
                    "document_revision": "fixed",
                    "preceding_context": "before",
                    "following_context": "after",
                }
            )
            mapping.append({"item_id": key, "query_type": kind, "subset": "calibration"})
    for name, data in (
        ("reviewer/calibration.jsonl", rows),
        ("coordinator/mapping.jsonl", mapping),
    ):
        p = package / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data).encode())
    save_json(
        package / "manifest.json",
        {
            "files_sha256": {
                "reviewer/calibration.jsonl": file_hash(package / "reviewer/calibration.jsonl")
            }
        },
    )
    return package


class Socket:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def connector(*args, **kwargs):
    return Socket()


class Server:
    def __init__(self):
        self.posts = []
        self.reject_schema = False
        self.bad_evidence = False

    def __call__(self, c, route, payload):
        if route == "models":
            return {"data": [{"id": c.model}]}
        self.posts.append(payload)
        if self.reject_schema and "response_format" in payload:
            raise ApiError(400, code="http_error")
        j = {
            "relevance": 2,
            "evidence": "invented" if self.bad_evidence else "--enable",
            "rationale": "Частичный ответ ✅",
            "disputed": False,
        }
        return {
            "model": c.model,
            "choices": [
                {"finish_reason": "stop", "message": {"content": json.dumps(j, ensure_ascii=False)}}
            ],
            "usage": {"prompt_tokens": 200, "completion_tokens": 30},
        }


@pytest.mark.parametrize("address", ["10.0.0.2", "172.16.0.2", "172.31.255.2", "192.168.2.2"])
def test_exact_private_lan_allowed(config, address):
    c = replace(config, base_url=f"http://{address}:1234/v1", allowed_host=address).validate()
    assert c.url("models") == f"http://{address}:1234/v1/models"


@pytest.mark.parametrize(
    "address",
    [
        "8.8.8.8",
        "100.64.0.2",
        "169.254.1.2",
        "127.0.0.2",
        "0.0.0.0",
        "224.0.0.2",
        "localhost",
        "192.168.50.2.evil",
        "xx.x.x.2",
        "[::1]",
    ],
)
def test_lan_rejects_non_rfc1918_or_dns(config, address):
    with pytest.raises(ValueError):
        replace(config, base_url=f"http://{address}:1234/v1", allowed_host=address).validate()


@pytest.mark.parametrize(
    "change",
    [
        {"allowed_host": "192.168.50.3"},
        {"allowed_port": 80},
        {"base_url": "http://192.168.50.2/v1"},
        {"base_url": "http://192.168.50.2:1234/v1?redirect=x"},
        {"base_url": "http://user:pass@192.168.50.2:1234/v1"},
        {"base_url": "http://192.168.50.2:1234/other/v1"},
        {"base_url": "https://api.external.invalid/v1", "mode": "remote"},
    ],
)
def test_lan_rejects_endpoint_change(config, change):
    with pytest.raises(ValueError):
        replace(config, **change).validate()


def test_localhost_is_pinned_to_loopback():
    c = Config(base_url="http://localhost:1234/v1").validate()
    assert c.url("models") == "http://127.0.0.1:1234/v1/models"
    with pytest.raises(ValueError):
        c.url("http://8.8.8.8/")


def test_dotenv_lan_no_overwrite_no_secret_output(tmp_path):
    path = tmp_path / ".env"
    content = (
        "LLM_CONNECTION_MODE=lan\nOPENAI_BASE_URL=http://192.168.50.2:1234/v1\n"
        "LLM_ALLOWED_HOST=192.168.50.2\nLLM_ALLOWED_PORT=1234\nOPENAI_API_KEY=secret-value\n"
    )
    path.write_text(content)
    c = load_config(path, {})
    assert c.mode == "lan" and c.max_tokens == 512 and c.max_concurrency == 1
    assert path.read_text() == content
    assert "secret-value" not in repr(c) + json.dumps(c.public())


def test_http_auth_optional_utf8_and_no_proxy_redirect(monkeypatch, config):
    import urllib.request

    captured = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, *args):
            return b'{"data":[]}'

    class Opener:
        def open(self, request, timeout):
            captured.append(request)
            return Response()

    handlers = []

    def build(*args):
        handlers.extend(args)
        return Opener()

    monkeypatch.setattr(urllib.request, "build_opener", build)
    http_json(config, "models")
    assert captured[-1].get_header("Authorization") is None
    http_json(replace(config, api_key="local-token"), "models")
    assert captured[-1].get_header("Authorization") == "Bearer local-token"
    assert handlers[0].proxies == {}
    with pytest.raises(ValueError):
        handlers[1].redirect_request(None, None, 302, "", {}, "http://external.invalid/")


@pytest.mark.parametrize(
    "status,body,code",
    [
        (401, b"bad", "unauthorized"),
        (403, b"bad", "forbidden"),
        (404, b"bad", "not_found"),
        (429, b"bad", "rate_limited"),
        (500, b"bad", "server_error"),
        (503, b"bad", "service_unavailable"),
        (400, b"context length exceeded", "context_length_exceeded"),
        (400, b"model not loaded", "model_not_loaded"),
    ],
)
def test_diagnostic_never_echoes_error_body(monkeypatch, config, status, body, code):
    import urllib.request

    class Opener:
        def open(self, *args, **kwargs):
            raise HTTPError(
                "http://192.168.50.2:1234/v1/models",
                status,
                "secret-value",
                {},
                io.BytesIO(body + b" secret-value"),
            )

    monkeypatch.setattr(urllib.request, "build_opener", lambda *args: Opener())
    with pytest.raises(ApiError) as exc:
        http_json(config, "models")
    assert exc.value.code == code
    assert "secret-value" not in str(exc.value)


@pytest.mark.parametrize(
    "error,code",
    [
        (ConnectionRefusedError(errno.ECONNREFUSED, "private"), "connection_refused"),
        (TimeoutError(), "connection_timeout"),
        (OSError(errno.ENETUNREACH, "private"), "network_unreachable"),
    ],
)
def test_tcp_diagnostics(error, code, config):
    assert network_code(error) == code

    def fail(*args, **kwargs):
        raise error

    result = check(
        config, transport=lambda *args: pytest.fail("HTTP after failed TCP"), connector=fail
    )
    assert result["diagnostic"] == code


def test_reproducible_ten_pairs_and_no_audit(package):
    _, items, types = select(package)
    assert len(items) == 10 and Counter(types.values()) == dict.fromkeys(TYPES, 2)
    assert select(package)[1] == items
    assert not (package / "reviewer/audit.jsonl").exists()


def test_ten_smoke_outputs_resume_and_separation(config, package, tmp_path):
    server = Server()
    root = tmp_path / "smoke-root"
    result = smoke(
        config,
        package=package,
        root=root,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert result["status"] == "passed" and result["summary"]["successful_pairs"] == 10
    assert result["summary"]["json_valid_fraction_per_response"] == 1
    assert result["summary"]["evidence_valid_fraction_per_schema_valid_response"] == 1
    assert set(result["summary"]["performance_valid_pairs"]["forecasts"]) == {
        "252",
        "264",
        "1511",
        "2027",
    }
    assert not list(root.rglob("judgments.sqlite3"))
    for p in server.posts:
        data = json.loads(p["messages"][1]["content"])
        assert (
            not {"query_type", "strategy", "rank", "score", "source_anchor", "human_grade"}
            & data.keys()
        )
    again = smoke(
        config,
        resume=Path(result["run_directory"]),
        package=package,
        root=root,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert again["status"] == "passed" and len(server.posts) == 10
    with pytest.raises(ValueError):
        smoke(
            replace(config, model="different"),
            resume=Path(result["run_directory"]),
            package=package,
            root=root,
            transport=server,
            connector=connector,
        )


def test_schema_fallback_and_invalid_evidence_never_success(config, package, tmp_path):
    server = Server()
    server.reject_schema = True
    result = smoke(
        config,
        package=package,
        root=tmp_path / "ok",
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert result["summary"]["successful_pairs"] == 10
    assert result["output_mode"] == "validated_json"
    assert len(server.posts) == 11
    assert result["summary"]["retry_requests"] == 1
    server = Server()
    server.bad_evidence = True
    result = smoke(
        config,
        package=package,
        root=tmp_path / "bad",
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert result["summary"]["successful_pairs"] == 0
    assert result["summary"]["failed_pairs"] == 10
    assert result["summary"]["error_counts"]["invalid_evidence"] == 20
    assert result["summary"]["performance_valid_pairs"]["forecasts"] is None
    for path in (Path(result["run_directory"]) / "records").glob("*.json"):
        assert read_json(path)["relevance"] is None


def test_models_mismatch_never_auto_selects_or_posts(config):
    def api(c, route, payload):
        assert route == "models"
        return {"data": [{"id": "other-model"}]}

    result = check(config, transport=api, connector=connector)
    assert result["status"] == "failed" and result["diagnostic"] == "model_id_mismatch"
    assert result["available_models"] == ["other-model"]


def test_no_observations_no_fake_metrics(config):
    summary = summarize([], config)
    assert summary["mean_latency_seconds_all_attempted"] is None
    assert summary["json_valid_fraction_per_response"] is None
    assert summary["scientific_relevance_accuracy"] is None


def test_invalid_http_json_and_utf8_are_safe(monkeypatch, config):
    import urllib.request

    class Response:
        raw = b""

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, *args):
            return self.raw

    class Opener:
        def open(self, *args, **kwargs):
            return response

    response = Response()
    monkeypatch.setattr(urllib.request, "build_opener", lambda *args: Opener())
    for raw, code in ((b"not-json", "invalid_json"), (b"\xff", "invalid_utf8")):
        response.raw = raw
        with pytest.raises(ApiError) as exc:
            http_json(config, "models")
        assert exc.value.code == code
    response.raw = b'{"data":"secret-value"}'
    with pytest.raises(ApiError) as exc:
        http_json(replace(config, api_key="secret-value"), "models")
    assert exc.value.code == "secret_echo_rejected"
    assert "secret-value" not in str(exc.value)


def test_secrets_redacted_from_coordinator_metadata(config, package, tmp_path):
    c = replace(config, api_key="secret-value", studio_version="secret-value")
    assert "secret-value" not in json.dumps(c.public())
    result = smoke(
        c,
        package=package,
        root=tmp_path / "metadata-smoke",
        transport=Server(),
        connector=connector,
        sleep=lambda _: None,
    )
    assert "secret-value" not in json.dumps(result)
    for path in Path(result["run_directory"]).rglob("*.json"):
        assert "secret-value" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["../tun", "tun name", "tun\n1", "x" * 16])
def test_invalid_vpn_interface_rejected(config, name):
    with pytest.raises(ValueError):
        replace(config, network_interface=name).validate()


def test_vpn_interface_loaded_and_local_rejected(tmp_path, config):
    p = tmp_path / ".env"
    p.write_text(
        "LLM_CONNECTION_MODE=lan\nOPENAI_BASE_URL=http://192.168.50.2:1234/v1\n"
        "LLM_ALLOWED_HOST=192.168.50.2\nLLM_ALLOWED_PORT=1234\n"
        "LLM_NETWORK_INTERFACE=outline-tun1\n"
    )
    assert load_config(p, {}).network_interface == "outline-tun1"
    with pytest.raises(ValueError):
        Config(network_interface="outline-tun1").validate()


@pytest.mark.parametrize("fail", [False, True])
def test_vpn_socket_binds_before_connect_and_never_falls_back(monkeypatch, config, fail):
    import socket

    from adaptive_rag.annotation32.api import connect_socket

    events = []

    class BoundSocket:
        def settimeout(self, value):
            events.append(("timeout", value))

        def setsockopt(self, level, option, value):
            events.append(("interface", value))

        def connect(self, address):
            events.append(("connect", address))
            if fail:
                raise PermissionError("test bind-only path failed")

        def close(self):
            events.append(("close",))

    monkeypatch.setattr(socket, "socket", lambda *a: BoundSocket())
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: pytest.fail("VPN fallback"))
    c = replace(config, network_interface="outline-tun1")
    if fail:
        with pytest.raises(PermissionError):
            connect_socket(c, (c.allowed_host, c.allowed_port), 7)
        assert events[-1] == ("close",)
    else:
        connect_socket(c, (c.allowed_host, c.allowed_port), 7)
    assert events[:3] == [
        ("timeout", 7),
        ("interface", b"outline-tun1\0"),
        ("connect", (c.allowed_host, c.allowed_port)),
    ]
    with pytest.raises(ValueError):
        connect_socket(c, ("192.168.50.3", c.allowed_port), 7)


def test_vpn_http_uses_bound_connection_and_tcp_probe(monkeypatch, config):
    import urllib.request

    from adaptive_rag.annotation32 import api, lan

    c = replace(config, network_interface="outline-tun1")
    captured = []
    sock = Socket()

    def connect(current, address, timeout, source_address=None):
        captured.append((current.network_interface, address, timeout))
        return sock

    monkeypatch.setattr(api, "connect_socket", connect)
    monkeypatch.setattr(lan, "connect_socket", connect)

    def do_open(self, connection_class, request):
        conn = connection_class(c.allowed_host, port=c.allowed_port, timeout=9)
        conn.connect()
        assert conn.sock is sock
        return "bound"

    monkeypatch.setattr(urllib.request.HTTPHandler, "do_open", do_open)
    assert api.InterfaceHTTPHandler(c).http_open(None) == "bound"
    assert lan.tcp_probe(c)["status"] == "passed"
    assert captured == [
        ("outline-tun1", (c.allowed_host, c.allowed_port), 9),
        ("outline-tun1", (c.allowed_host, c.allowed_port), 10),
    ]


def test_remote_http_close_diagnostic():
    import http.client

    assert network_code(http.client.RemoteDisconnected()) == "remote_disconnected"
