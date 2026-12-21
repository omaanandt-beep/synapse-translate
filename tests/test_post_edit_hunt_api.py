"""
tests/test_post_edit_hunt_api.py
--------------------------------
Tests for:
1. Ollama QA post-edit retry loop (repairs on retry + marks failed_qa after 2 retries)
2. tree-sitter JSX/TSX `synapse hunt` scanner & `--apply`
3. FastAPI server (`server/app.py`) endpoints
"""

import json

from fastapi.testclient import TestClient

from hunt.scanner import apply_hunt_findings, hunt_file, hunt_path
from server.app import create_app
from sync_engine import _translate_with_qa_retry
from translator import OfflineTranslator


def test_post_edit_loop_repairs_translation_on_retry(monkeypatch):
    tr = OfflineTranslator()
    monkeypatch.setattr(tr, "translate_safe", lambda *a, **kw: ("नमस्ते दुनिया", "ollama", 10))
    calls = []

    def fake_post_edit(source_text, bad_translation, qa_issues, from_code, to_code, model):
        calls.append(qa_issues)
        return "नमस्ते {user}"

    monkeypatch.setattr("ollama_engine.post_edit_with_ollama", fake_post_edit)
    out, qa, status = _translate_with_qa_retry(
        tr,
        "Hello {user}",
        "en",
        "hi",
        engine="ollama",
        ollama_model="qwen2.5:3b",
        max_retries=2,
    )
    assert len(calls) == 1
    assert out == "नमस्ते {user}"
    assert qa["status"] == "PASS"
    assert status == "machine"


def test_post_edit_loop_marks_failed_qa_after_max_retries(monkeypatch):
    tr = OfflineTranslator()
    monkeypatch.setattr(tr, "translate_safe", lambda *a, **kw: ("नमस्ते दुनिया", "ollama", 10))
    attempts = []

    def always_bad(source_text, bad_translation, qa_issues, from_code, to_code, model):
        attempts.append(1)
        return "अभी भी गलत"

    monkeypatch.setattr("ollama_engine.post_edit_with_ollama", always_bad)
    _, qa, status = _translate_with_qa_retry(
        tr,
        "Hello {user} {count}",
        "en",
        "hi",
        engine="ollama",
        ollama_model="qwen2.5:3b",
        max_retries=2,
    )
    assert len(attempts) == 2
    assert qa["status"] == "FAIL"
    assert status == "failed_qa"


def test_hunt_jsx_tsx_and_apply(tmp_path):
    comp = tmp_path / "Banner.tsx"
    comp.write_text(
        'export function Banner() {\n'
        '  return (\n'
        '    <div className="hero-banner" data-testid="banner">\n'
        '      <h1>Welcome Back</h1>\n'
        '      <input placeholder="Enter email address" />\n'
        '      <style>{".a { color: red; }"}</style>\n'
        '    </div>\n'
        '  );\n'
        '}\n',
        encoding="utf-8",
    )
    findings = hunt_file(str(comp))
    texts = [f.text for f in findings]
    assert "Welcome Back" in texts
    assert "Enter email address" in texts
    assert "hero-banner" not in texts
    assert "banner" not in texts

    locale_out = tmp_path / "en.json"
    mod_files, extracted = apply_hunt_findings(findings, str(locale_out))
    assert mod_files == 1
    assert extracted == 2
    updated_src = comp.read_text(encoding="utf-8")
    assert '{t("' in updated_src
    locale = json.loads(locale_out.read_text(encoding="utf-8"))
    assert set(locale.values()) == {"Welcome Back", "Enter email address"}

    # Re-scanning should find 0 remaining hardcoded strings
    assert hunt_path(str(tmp_path)) == []


def test_fastapi_endpoints_end_to_end(tmp_path):
    tr = OfflineTranslator()
    tr.translate = lambda text, src, tgt: (f"[{tgt}] {text}", "direct")  # type: ignore[method-assign]
    tm_path = str(tmp_path / "api_tm.sqlite")
    app = create_app(tm_path=tm_path, translator=tr)
    client = TestClient(app)

    # /health
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["bind"] == "127.0.0.1"

    # /translate (miss then TM cache hit)
    r1 = client.post("/translate", json={"text": "Hi {user}", "source": "en", "target": "es"})
    assert r1.status_code == 200
    assert r1.json()["translation"] == "[es] Hi {user}"
    r2 = client.post("/translate", json={"text": "Hi {user}", "source": "en", "target": "es"})
    assert r2.status_code == 200
    assert r2.json()["route"] == "tm_cache"

    # /tm/review + /tm/stats + /tm/entries
    rr = client.post("/tm/review", json={"source_text": "Hi {user}", "target_lang": "es", "target_text": "Hola {user}"})
    assert rr.status_code == 200
    assert rr.json()["status"] == "reviewed"
    assert client.get("/tm/stats").json()["by_status"]["reviewed"] == 1
    assert client.get("/tm/entries?status=reviewed").json()["count"] == 1

    # /translate/batch
    rb = client.post("/translate/batch", json={"text": "Save", "source": "en", "targets": ["hi", "fr"]})
    assert rb.status_code == 200
    assert len(rb.json()["results"]) == 2

    # /translate/file (.json, .yaml, .po)
    rf = client.post("/translate/file", json={"content": '{"k": "Hello"}', "filename": "en.json", "source": "en", "target": "fr"})
    assert rf.status_code == 200
    assert json.loads(rf.json()["translated"])["k"] == "[fr] Hello"

    ry = client.post("/translate/file", json={"content": "k: Hello\n", "filename": "en.yaml", "source": "en", "target": "hi"})
    assert ry.status_code == 200
    assert "[hi] Hello" in ry.json()["translated"]

    # /sync
    en_json = tmp_path / "en.json"
    en_json.write_text(json.dumps({"greet": "Good morning"}), encoding="utf-8")
    rs = client.post("/sync", json={"source_path": str(en_json), "targets": ["mr"], "lock_path": str(tmp_path / "synapse.lock")})
    assert rs.status_code == 200
    assert rs.json()["targets"]["mr"]["counts"]["translated"] == 1

    # /hunt
    jsx = tmp_path / "Btn.jsx"
    jsx.write_text('export default () => <button>Click me</button>;\n', encoding="utf-8")
    rh = client.post("/hunt", json={"path": str(jsx)})
    assert rh.status_code == 200
    assert rh.json()["count"] == 1
    assert rh.json()["findings"][0]["text"] == "Click me"
