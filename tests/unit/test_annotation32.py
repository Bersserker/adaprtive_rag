import json
from dataclasses import replace
from pathlib import Path
from threading import Lock
from time import sleep

import pytest

from adaptive_rag.annotation.store import Store
from adaptive_rag.annotation32.api import ApiError, call
from adaptive_rag.annotation32.common import initialize, load_items, progress, save_json
from adaptive_rag.annotation32.config import Config, load_config
from adaptive_rag.annotation32.llm import annotate, config_hash, preflight
from adaptive_rag.annotation32.migration import allowed
from adaptive_rag.annotation32.quality import compare
from adaptive_rag.annotation32.workflow import audit_available, freeze, require_audit_freeze
from adaptive_rag.data.io import file_hash


@pytest.fixture
def package(tmp_path):
    p = tmp_path / "package"
    files = {}
    for subset in ("calibration", "audit", "production"):
        rows = [
            {
                "item_id": f"{subset}-{i}",
                "query_id": f"q-{i // 2}",
                "chunk_id": f"c-{i}",
                "query_text": "How to enable?",
                "chunk_text": "Use --enable. Символ ✅.",
                "section_path": ["Section"],
                "document_revision": "fixed",
                "preceding_context": "before",
                "following_context": "after",
            }
            for i in range(4)
        ]
        path = p / f"reviewer/{subset}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)).encode())
        files[f"reviewer/{subset}.jsonl"] = file_hash(path)
    save_json(
        p / "manifest.json",
        {
            "files_sha256": files,
            "subset_pairs": dict.fromkeys(("calibration", "audit", "production"), 4),
            "subset_queries": dict.fromkeys(("calibration", "audit", "production"), 2),
        },
    )
    return p


@pytest.fixture
def config():
    return Config(model="local-model", model_revision="sha256:fixed", max_retries=1)


class FakeAPI:
    def __init__(self):
        self.calls = []
        self.active = self.peak = 0
        self.lock = Lock()
        self.reject_schema = False
        self.invalid_once = False

    def __call__(self, config, route, payload):
        self.calls.append((route, payload))
        if route == "models":
            return {"data": [{"id": "local-model"}]}
        if self.reject_schema and "response_format" in payload:
            raise ApiError(400)
        with self.lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
        sleep(0.005)
        with self.lock:
            self.active -= 1
        judgment = {
            "relevance": 3,
            "evidence": "--enable",
            "rationale": "Прямой ответ ✅",
            "disputed": False,
        }
        if self.invalid_once:
            judgment["evidence"] = "invented"
            self.invalid_once = False
        return {
            "model": "local-model",
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": json.dumps(judgment, ensure_ascii=False)},
                }
            ],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


def test_env_precedence_and_no_secret_repr_or_manifest(tmp_path):
    path = tmp_path / "dotenv"
    path.write_text(
        'OPENAI_API_KEY="DO_NOT_PRINT"\nOPENAI_MODEL=dotenv-model\n', encoding="utf-8-sig"
    )
    c = load_config(path, {"OPENAI_MODEL": "env-model"})
    assert c.model == "env-model"
    assert "DO_NOT_PRINT" not in repr(c)
    assert "DO_NOT_PRINT" not in json.dumps(c.public())
    assert config_hash(c) == config_hash(replace(c, api_key="ROTATED"))
    path.write_text("not a valid env line=DO_NOT_PRINT")
    with pytest.raises(ValueError) as exc:
        load_config(path, {})
    assert "DO_NOT_PRINT" not in str(exc.value)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:1234/v1",
        "http://example.org/v1",
        "http://user:secret@127.0.0.1/v1",
        "http://127.0.0.1/v1?x=secret",
        "https://127.0.0.1/v1",
    ],
)
def test_local_guard(url):
    with pytest.raises(ValueError):
        Config(base_url=url).validate()


def test_remote_explicit_https_and_license_terms():
    with pytest.raises(ValueError):
        Config(mode="remote", base_url="https://provider.invalid/v1", api_key="secret").validate()
    c = Config(
        mode="remote",
        base_url="https://provider.invalid/v1",
        api_key="secret",
        remote_data_approved=True,
        remote_terms_reviewed=True,
    ).validate()
    assert c.mode == "remote"
    with pytest.raises(ValueError):
        replace(c, base_url="http://provider.invalid/v1").validate()


def test_retry_429_and_no_retry_auth(config):
    calls = []
    waits = []

    def temporary(*args):
        calls.append(1)
        if len(calls) == 1:
            raise ApiError(429, 3)
        return {"ok": True}

    assert call(config, "models", transport=temporary, sleep=waits.append) == {"ok": True}
    assert waits == [3]

    def unauthorized(*args):
        raise ApiError(401)

    with pytest.raises(ApiError) as exc:
        call(
            config, "models", transport=unauthorized, sleep=lambda _: pytest.fail("must not retry")
        )
    assert exc.value.status == 401


def test_preflight_resume_concurrency_and_source_isolation(tmp_path, package, config):
    api = FakeAPI()
    probe = tmp_path / "probe.json"
    api.invalid_once = True
    report = preflight(config, probe, 2, package=package, transport=api, sleep=lambda _: None)
    assert report["status"] == "passed"
    assert report["examples"][0]["validation_attempts"] == 2
    assert report["performance"]["forecasts"]["252"]["input_tokens"] == 37800
    assert report["performance"]["forecasts"]["2027"]["cost"] is None
    assert "Прямой" in probe.read_text(encoding="utf-8")
    work = tmp_path / "work"
    result = annotate(
        config, probe, 4, package=package, work=work, transport=api, sleep=lambda _: None
    )
    assert result["total_saved"] == 4 and api.peak == 2
    assert not (work / "judgments/human").exists()
    assert (work / "llm_calibration/judgments/llm/judgments.sqlite3").exists()
    count = len(api.calls)
    result = annotate(config, probe, 4, package=package, work=work, transport=api)
    assert result["completed_this_call"] == 0
    assert len(api.calls) == count + 1  # /models refresh only
    for route, payload in api.calls:
        if route == "chat/completions":
            text = payload["messages"][1]["content"]
            assert all(
                x not in text
                for x in ("strategy_id", "source_anchor", "human_grade", "rank", "score")
            )
    with pytest.raises(ValueError):
        annotate(
            replace(config, temperature=0.2), probe, 1, package=package, work=work, transport=api
        )


def test_schema_fallback_and_utf8_json(config, package, tmp_path):
    api = FakeAPI()
    api.reject_schema = True
    report = preflight(
        config, tmp_path / "probe.json", 2, package=package, transport=api, sleep=lambda _: None
    )
    assert report["status"] == "passed"
    assert report["effective_output_mode"] == "validated_json"
    assert all(r["output_mode"] == "validated_json" for r in report["examples"])
    assert report["utf8_validated"] and report["evidence_validated"]


def test_probe_unavailable_has_no_fake_metrics(config, tmp_path):
    def unavailable(*args):
        raise ApiError()

    report = preflight(config, tmp_path / "probe.json", transport=unavailable, sleep=lambda _: None)
    assert report["status"] == "unavailable"
    assert report["examples"] == [] and "performance" not in report


def test_query_progress_and_no_fabricated_quality(package, tmp_path):
    _, items = load_items("calibration", package)
    p = progress(items, {items[0]["item_id"]: True, items[1]["item_id"]: True})
    assert p["pairs_done"] == 2 and p["queries_done"] == 1
    mapping = [{"item_id": r["item_id"], "query_type": "type"} for r in items]
    result, errors = compare([], [], items, mapping, iterations=20)
    assert result["status"] == "awaiting_human_judgments"
    assert result["overall"]["accuracy"] is None
    assert result["bootstrap"]["intervals"] is None and not errors


def test_real_grade_metrics_direction_binary_bootstrap(package, tmp_path):
    _, items = load_items("calibration", package)
    mapping = [
        {"item_id": r["item_id"], "query_type": "a" if i < 2 else "b"} for i, r in enumerate(items)
    ]
    h = Store(tmp_path / "judgments", "human", "d")
    llm_store = Store(tmp_path / "judgments", "llm", "d")
    human = []
    llm = []
    for i, item in enumerate(items):
        base = {"evidence": "--enable", "rationale": "synthetic exercise", "disputed": False}
        human.append(h.save("reviewer", item, {**base, "relevance": i}))
        llm.append(llm_store.save("model", item, {**base, "relevance": 3 - i}))
    result, errors = compare(human, llm, items, mapping, iterations=50)
    assert result["overall"]["accuracy"] == 0
    assert result["overall"]["difference_3"] == 0.5
    assert result["overall"]["severe_difference_at_least_2"] == 0.5
    assert result["overall"]["binary_accuracy"] == 0
    assert result["bootstrap"]["groups"] == 2
    assert result["agreement_by_relevance_grade"]["0"]["recall"] == 0
    assert len(errors) == 4
    assert result == compare(human, llm, items, mapping, iterations=50)[0]
    with pytest.raises(ValueError):
        compare(llm, human, items, mapping)


def test_audit_and_production_fail_closed(package, tmp_path, config):
    work = tmp_path / "work"
    initialize(package, work)
    assert not audit_available(work)
    with pytest.raises(ValueError):
        require_audit_freeze(work)
    with pytest.raises(ValueError):
        load_items("production", package)
    with pytest.raises(ValueError):
        annotate(config, tmp_path / "missing", 1, "audit", package, work)
    with pytest.raises(ValueError):
        freeze(
            config,
            tmp_path / "missing",
            tmp_path / "h",
            tmp_path / "llm_store",
            tmp_path / "criteria",
            work,
            package,
        )


@pytest.mark.parametrize(
    "path",
    [
        "../evil",
        "/etc/passwd",
        "C:/evil",
        "artifacts/annotation/stage32/.env",
        "artifacts/models/a.gguf",
        "data/raw/k8s_docs/test.jsonl",
        "artifacts/annotation/stage32/CON.txt",
        "artifacts/annotation/stage32/a\\b",
        "artifacts/annotation/stage32/key.pem",
    ],
)
def test_bundle_excludes_unsafe_secret_and_test(path):
    assert not allowed(path)


def test_full_freeze_unlocks_only_unchanged_candidate(tmp_path, package, config, monkeypatch):
    import adaptive_rag.annotation32.llm as llm_module
    import adaptive_rag.annotation32.workflow as workflow
    from adaptive_rag.data.io import read_jsonl

    monkeypatch.chdir(tmp_path)
    guidelines = Path("guidelines.md")
    guidelines.write_text("Synthetic rubric for a technical gate test only")
    method = Path("method.py")
    method.write_text("# synthetic method")
    monkeypatch.setattr(workflow, "GUIDELINES", guidelines)
    monkeypatch.setattr(llm_module, "GUIDELINES", guidelines)
    monkeypatch.setattr(workflow, "method_files", lambda: [guidelines, method])
    api = FakeAPI()
    probe = tmp_path / "probe.json"
    assert preflight(config, probe, 2, package=package, transport=api)["status"] == "passed"
    work = tmp_path / "work"
    annotate(config, probe, 4, package=package, work=work, transport=api)
    llm_path = work / "llm_calibration/llm-draft.jsonl"
    path, items = load_items("calibration", package)
    mapping = package / "coordinator/mapping.jsonl"
    mapping.parent.mkdir()
    mapping.write_text(
        "".join(json.dumps({"item_id": r["item_id"], "query_type": "toy"}) + "\n" for r in items)
    )
    human_store = Store(work / "judgments", "human", file_hash(path))
    for r in items:
        human_store.save(
            "independent-person",
            r,
            {
                "relevance": 3,
                "evidence": "--enable",
                "rationale": "Synthetic gate test",
                "disputed": False,
                "guidelines_sha256": file_hash(guidelines),
            },
        )
    human_path = tmp_path / "human.jsonl"
    human_path.write_text(human_store.export("independent-person"))
    criteria = tmp_path / "criteria.json"
    save_json(
        criteria,
        {
            "minimum_quadratic_weighted_kappa": 0.7,
            "minimum_kappa_ci_lower": 0.6,
            "minimum_binary_accuracy": 0.9,
            "maximum_severe_difference_rate": 0.05,
            "require_full_paired_coverage": True,
            "require_exact_valid_evidence": True,
        },
    )
    record = freeze(
        config, probe, human_path, llm_path, criteria, work, package, accept_proposed=True
    )
    assert record["calibration_pairs"] == 4
    assert audit_available(work)
    require_audit_freeze(work, config, probe, package)
    with pytest.raises(ValueError):
        require_audit_freeze(work, replace(config, temperature=0.1), probe, package)
    method.write_text("# changed method")
    assert not audit_available(work)
    assert all(r["judgment_source"] == "llm" for r in read_jsonl(llm_path))
