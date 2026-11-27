"""
Tests for fix_writer / fix_rewriter with the LLM replaced by a fake,
so they run offline and deterministically.
"""

import json
import types

import pytest

from nodes import fix_rewriter, fix_writer


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return types.SimpleNamespace(content=self.reply)


def _big_source():
    return "".join(f"def f{i}():\n    return {i}\n" for i in range(300))


@pytest.fixture(autouse=True)
def no_real_test_run(monkeypatch):
    """fix_writer records a baseline by running the repo's tests; keep these unit tests offline."""
    fake = lambda *a, **k: {"output": "", "full_output": "", "passed": True, "returncode": 0}
    monkeypatch.setattr(fix_writer, "run_tests", fake)


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "m.py").write_text(_big_source())
    return tmp_path


def _state(repo, **extra):
    source = (repo / "m.py").read_text()
    state = {
        "issue_title": "f200 returns wrong value",
        "issue_body": "f200 should return 999",
        "bug_explanation": "wrong constant",
        "buggy_file": "m.py",
        "buggy_file_content": source,
        "bug_line_numbers": "lines 401-402",
        "repo_local_path": str(repo),
        "fix_attempts": 0,
    }
    state.update(extra)
    return state


def _patch_reply(replacement="    return 999", start=402, end=402):
    return json.dumps({
        "start_line": start, "end_line": end,
        "replacement": replacement, "fix_explanation": "changed constant",
    })


def test_fix_writer_patches_big_file_without_truncating_it(repo, monkeypatch):
    monkeypatch.setattr(fix_writer, "llm", FakeLLM(_patch_reply()))
    original = (repo / "m.py").read_text()

    out = fix_writer.fix_writer_node(_state(repo))

    on_disk = (repo / "m.py").read_text()
    assert on_disk == out["fixed_code"]
    assert "    return 999" in on_disk
    assert len(on_disk.splitlines()) == len(original.splitlines())   # tail not lost
    assert on_disk.endswith("def f299():\n    return 299\n")
    assert out["fix_attempts"] == 1
    assert "error_message" not in out


def test_fix_writer_falls_back_to_original_on_bad_reply(repo, monkeypatch):
    monkeypatch.setattr(fix_writer, "llm", FakeLLM("no json here"))
    original = (repo / "m.py").read_text()

    out = fix_writer.fix_writer_node(_state(repo))

    assert out["error_message"]
    assert out["fixed_code"] == original
    assert (repo / "m.py").read_text() == original                    # disk untouched
    assert out["fix_attempts"] == 1


def test_fix_writer_rejects_patch_outside_window(repo, monkeypatch):
    monkeypatch.setattr(fix_writer, "llm", FakeLLM(_patch_reply(start=1, end=2)))
    original = (repo / "m.py").read_text()

    out = fix_writer.fix_writer_node(_state(repo))

    assert "outside the lines shown" in out["error_message"]
    assert (repo / "m.py").read_text() == original


def test_fix_rewriter_patches_the_original_not_the_failed_attempt(repo, monkeypatch):
    original = (repo / "m.py").read_text()
    # Simulate a failed first attempt that is already on disk.
    first_try = original.replace("    return 200", "    return 424242")
    (repo / "m.py").write_text(first_try)

    fake = FakeLLM(_patch_reply("    return 999"))
    monkeypatch.setattr(fix_rewriter, "llm", fake)
    state = _state(
        repo,
        buggy_file_content=original,
        fixed_code=first_try,
        test_output="FAILED test_f200: expected 999",
        fix_attempts=1,
    )

    out = fix_rewriter.fix_rewriter_node(state)

    assert "return 999" in out["fixed_code"]
    assert "424242" not in out["fixed_code"]          # failed attempt discarded
    assert (repo / "m.py").read_text() == out["fixed_code"]
    assert out["fix_attempts"] == 2
    assert "FAILED test_f200" in fake.prompts[0]          # model saw the failure
    assert "+    return 424242" in fake.prompts[0]           # ...and its own previous diff
