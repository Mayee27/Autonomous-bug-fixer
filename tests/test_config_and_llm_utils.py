import pathlib

import pytest

import config
from tools.llm_utils import extract_json, find_file_paths

RETIRED_MODEL = "llama-3.3-70b-versatile"


def test_default_model_is_the_supported_replacement(monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert config.get_model_name() == "openai/gpt-oss-120b"


def test_model_can_be_overridden_from_environment(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "some/other-model")
    assert config.get_model_name() == "some/other-model"
    assert config.get_llm().model_name == "some/other-model"


def test_blank_override_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "")
    assert config.get_model_name() == config.DEFAULT_MODEL


def test_retired_model_is_not_hard_coded_in_any_node():
    root = pathlib.Path(__file__).resolve().parent.parent
    for path in (root / "nodes").glob("*.py"):
        assert RETIRED_MODEL not in path.read_text(), path.name


def test_extract_json_plain_object_and_list():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('["x.py", "y.py"]') == ["x.py", "y.py"]


def test_extract_json_handles_fences_and_chatter():
    reply = 'Here you go:\n```json\n{"buggy_file": "calc.py"}\n```\nHope that helps!'
    assert extract_json(reply) == {"buggy_file": "calc.py"}
    assert extract_json('Files: ["a.py", "b.py"] done') == ["a.py", "b.py"]


def test_extract_json_accepts_raw_newlines_inside_strings():
    assert extract_json('{"code": "line1\nline2"}') == {"code": "line1\nline2"}


def test_extract_json_raises_when_there_is_none():
    with pytest.raises(ValueError):
        extract_json("sorry, I can't do that")
    with pytest.raises(ValueError):
        extract_json("")


def test_find_file_paths_fallback():
    text = "The bug is probably in src/calc.py and also utils.js (not README.md)"
    assert find_file_paths(text) == ["src/calc.py", "utils.js"]
