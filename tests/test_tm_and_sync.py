"""
tests/test_tm_and_sync.py
-------------------------
Tests for SQLite Translation Memory and incremental `synapse sync` + `synapse.lock`.
"""

import json

from sync_engine import flatten_json, sync_localization
from tm.store import TranslationMemory, compute_glossary_version, compute_source_hash
from translator import OfflineTranslator


def test_tm_composite_key_and_status_lifecycle(tmp_path):
    tm = TranslationMemory(str(tmp_path / "tm.sqlite"))
    try:
        g1 = compute_glossary_version({"App": "App"})
        g2 = compute_glossary_version({"App": "MyApp"})
        assert g1 != g2
        assert compute_source_hash("Hello") == compute_source_hash("Hello")

        tm.put("Hello", "hi", "नमस्ते", glossary_version=g1, engine="argos", status="machine", key_name="greet")
        tm.put("Hello", "hi", "प्रणाम", glossary_version=g2, engine="argos", status="machine", key_name="greet")
        assert tm.get("Hello", "hi", g1, "argos").target_text == "नमस्ते"
        assert tm.get("Hello", "hi", g2, "argos").target_text == "प्रणाम"

        # Reviewed entry must never be overwritten by put()
        tm.mark_reviewed("Hello", "hi", "ह्यूमन नमस्ते", glossary_version=g1, engine="argos", key_name="greet")
        tm.put("Hello", "hi", "OVERWRITE", glossary_version=g1, engine="argos", status="machine", key_name="greet")
        assert tm.get("Hello", "hi", g1, "argos").target_text == "ह्यूमन नमस्ते"
        assert tm.get("Hello", "hi", g1, "argos").status == "reviewed"

        # Mark missing key stale
        stale_count = tm.mark_stale_for_missing_keys({"other_key"}, "hi")
        assert stale_count == 2
        assert tm.get("Hello", "hi", g1, "argos").status == "stale"

        st = tm.stats()
        assert st["total"] == 2
        assert st["by_status"]["stale"] == 2
    finally:
        tm.close()


def test_sync_incremental_preserves_reviewed_and_marks_stale(tmp_path):
    calls = []
    tr = OfflineTranslator()

    def fake_translate(text, src, tgt):
        calls.append((text, tgt))
        return f"[{tgt}] {text}", "direct"

    tr.translate = fake_translate  # type: ignore[method-assign]

    en_path = tmp_path / "en.json"
    tm_path = str(tmp_path / "tm.sqlite")
    lock_path = str(tmp_path / "synapse.lock")

    # 1. Initial sync
    en_path.write_text(json.dumps({"app": {"title": "Hello {user}"}, "old": "Bye"}), encoding="utf-8")
    res1 = sync_localization(str(en_path), ["hi", "mr"], tm_path=tm_path, lock_path=lock_path, translator=tr)
    assert res1["targets"]["hi"]["counts"]["translated"] == 2
    assert res1["targets"]["mr"]["counts"]["translated"] == 2
    assert len(calls) == 4

    # 2. Second sync with NO changes -> 0 new translations, all reused from TM
    calls.clear()
    res2 = sync_localization(str(en_path), ["hi", "mr"], tm_path=tm_path, lock_path=lock_path, translator=tr)
    assert res2["targets"]["hi"]["counts"]["reused"] == 2
    assert res2["targets"]["hi"]["counts"]["translated"] == 0
    assert len(calls) == 0

    # 3. Mark app.title reviewed in TM, modify source app.title, remove 'old', add 'new'
    tm = TranslationMemory(tm_path)
    tm.mark_reviewed("Hello {user}", "hi", "मानवीय स्वागत {user}", key_name="app.title")
    tm.close()

    en_path.write_text(json.dumps({"app": {"title": "Welcome {user}"}, "new": "Fresh"}), encoding="utf-8")
    calls.clear()
    res3 = sync_localization(str(en_path), ["hi"], tm_path=tm_path, lock_path=lock_path, translator=tr)
    hi_counts = res3["targets"]["hi"]["counts"]
    assert hi_counts["reviewed_kept"] == 1
    assert hi_counts["translated"] == 1  # only 'new'
    assert hi_counts["stale"] >= 1

    hi_out = flatten_json(json.loads((tmp_path / "hi.json").read_text(encoding="utf-8")))
    assert hi_out["app.title"] == "मानवीय स्वागत {user}"
    assert hi_out["new"] == "[hi] Fresh"

    lock = json.loads((tmp_path / "synapse.lock").read_text(encoding="utf-8"))
    assert lock["targets"]["hi"]["app.title"]["status"] == "reviewed"
    assert lock["targets"]["hi"]["old"]["status"] == "stale"
    assert lock["targets"]["hi"]["new"]["status"] == "machine"
