"""
Tests for: pre-existing ("baseline") test failures, and reliable PR creation.
These cover the two things that broke the first live run on issue #5.
"""

import subprocess
import sys
import types

import pytest

from nodes import fix_rewriter, fix_writer, test_runner as test_runner_node_module
from tools.github_tools import build_pr_body, commit_fix, redact
from tools.sandbox_tools import judge_results, parse_failures, run_tests

# The real pytest output from the calculator repo when its tests are run
# with --continue-on-collection-errors, before any fix.
BASELINE_OUTPUT = """\
=========================== short test summary info ============================
FAILED test_string_utils.py::test_reverse_string - AssertionError: assert 'he...
ERROR test_calculator.py - ZeroDivisionError: division by zero
1 failed, 2 passed, 1 error in 0.03s
"""

AFTER_FIX_OUTPUT = """\
=========================== short test summary info ============================
FAILED test_string_utils.py::test_reverse_string - AssertionError: assert 'he...
1 failed, 6 passed in 0.03s
"""

BASELINE = ["test_string_utils.py::test_reverse_string", "test_calculator.py"]


# ----------------------------------------------------------------- parsing
def test_parse_failures_reads_failed_and_error_lines():
    assert parse_failures(BASELINE_OUTPUT) == BASELINE
    assert parse_failures("3 passed in 0.01s") == []
    assert parse_failures("") == []


def test_parse_failures_has_no_duplicates():
    out = "FAILED a.py::t - x\nFAILED a.py::t - x\n"
    assert parse_failures(out) == ["a.py::t"]


def test_run_tests_full_output_keeps_summary_that_the_short_output_cuts_off(tmp_path):
    script = tmp_path / "noisy.py"
    script.write_text("print('x' * 5000)\nprint('FAILED t.py::t - boom')\nraise SystemExit(1)\n")
    res = run_tests(str(tmp_path), f"{sys.executable} {script}")
    assert "FAILED t.py::t" not in res["output"]        # cut at 3000 chars...
    assert parse_failures(res["full_output"]) == ["t.py::t"]  # ...but not here


# ----------------------------------------------------------------- verdict
def test_unrelated_failure_no_longer_blocks_a_correct_fix():
    """The exact situation from the live run."""
    verdict = judge_results(False, parse_failures(AFTER_FIX_OUTPUT), BASELINE)
    assert verdict["passed"] is True
    assert verdict["fixed"] == ["test_calculator.py"]
    assert verdict["known"] == ["test_string_utils.py::test_reverse_string"]
    assert verdict["new"] == []


def test_fix_that_breaks_another_test_is_not_a_pass():
    failures = ["test_string_utils.py::test_reverse_string", "test_calculator.py::test_add"]
    verdict = judge_results(False, failures, BASELINE)
    assert verdict["passed"] is False
    assert verdict["new"] == ["test_calculator.py::test_add"]


def test_nothing_fixed_is_not_a_pass():
    verdict = judge_results(False, list(BASELINE), BASELINE)
    assert verdict["passed"] is False and verdict["fixed"] == []


def test_all_green_is_a_pass_with_no_known_failures():
    assert judge_results(True, [], []) == {"passed": True, "new": [], "fixed": [], "known": []}


def test_crash_with_no_parsable_failures_is_not_a_pass():
    assert judge_results(False, [], BASELINE)["passed"] is False
    assert judge_results(False, [], [])["passed"] is False


# ------------------------------------------------- nodes (subprocess mocked)
def _fake_run_tests(output, passed=False):
    return lambda *a, **k: {"output": output, "full_output": output, "passed": passed, "returncode": 0 if passed else 1}


def test_test_runner_node_uses_baseline(tmp_path, monkeypatch):
    monkeypatch.setattr(test_runner_node_module, "run_tests", _fake_run_tests(AFTER_FIX_OUTPUT))
    state = {"repo_local_path": str(tmp_path), "baseline_failures": BASELINE}
    out = test_runner_node_module.test_runner_node(state)
    assert out["tests_passed"] is True
    assert out["known_failures"] == ["test_string_utils.py::test_reverse_string"]


def test_fix_writer_records_baseline_before_changing_the_file(tmp_path, monkeypatch):
    (tmp_path / "m.py").write_text("def f():\n    return 1\n")
    order = []

    def fake_tests(*a, **k):
        order.append("tests")
        return {"output": BASELINE_OUTPUT, "full_output": BASELINE_OUTPUT, "passed": False}

    class FakeLLM:
        def invoke(self, prompt):
            order.append("llm")
            return types.SimpleNamespace(
                content='{"start_line": 2, "end_line": 2, "replacement": "    return 2", "fix_explanation": "x"}')

    monkeypatch.setattr(fix_writer, "run_tests", fake_tests)
    monkeypatch.setattr(fix_writer, "llm", FakeLLM())
    state = {
        "issue_title": "t", "issue_body": "b", "bug_explanation": "e", "buggy_file": "m.py",
        "buggy_file_content": "def f():\n    return 1\n", "bug_line_numbers": "lines 2-2",
        "repo_local_path": str(tmp_path), "fix_attempts": 0,
    }
    out = fix_writer.fix_writer_node(state)

    assert out["baseline_failures"] == BASELINE
    assert order == ["tests", "llm"]                     # baseline measured first
    assert "return 2" in (tmp_path / "m.py").read_text()


def test_rewriter_prompt_tells_the_model_to_ignore_baseline_failures(tmp_path, monkeypatch):
    (tmp_path / "m.py").write_text("a\nb\nc\n")
    prompts = []

    class FakeLLM:
        def invoke(self, prompt):
            prompts.append(prompt)
            return types.SimpleNamespace(
                content='{"start_line": 2, "end_line": 2, "replacement": "B", "fix_explanation": "x"}')

    monkeypatch.setattr(fix_rewriter, "llm", FakeLLM())
    state = {
        "issue_title": "t", "bug_explanation": "e", "buggy_file": "m.py",
        "buggy_file_content": "a\nb\nc\n", "fixed_code": "a\nb\nc\n", "bug_line_numbers": "lines 2-2",
        "repo_local_path": str(tmp_path), "test_output": "boom", "fix_attempts": 1,
        "baseline_failures": BASELINE,
    }
    fix_rewriter.fix_rewriter_node(state)
    assert "test_string_utils.py::test_reverse_string" in prompts[0]
    assert "do NOT try to fix them" in prompts[0]


# --------------------------------------------------------------- git / PR
def _git(cwd, *args, env=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=env)


@pytest.fixture
def no_identity(monkeypatch):
    """Reproduce a fresh server (Render/Docker/CI): git has no user name or email."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.useConfigOnly")   # never guess an identity
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")
    for var in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def cloned_repo(tmp_path, no_identity):
    repo = tmp_path / "repo"
    repo.mkdir()
    env = None
    _git(repo, "init", "-q", "-b", "main")
    (repo / "calc.py").write_text("def divide(a, b):\n    return a / b\n")
    _git(repo, "add", "calc.py")
    # Seed commit uses an explicit one-off identity (the CLONED repo wouldn't have one).
    _git(repo, "-c", "user.name=seed", "-c", "user.email=seed@example.com", "commit", "-q", "-m", "init")
    return repo


def test_commit_fix_works_on_a_server_with_no_git_identity(cloned_repo):
    (cloned_repo / "calc.py").write_text("def divide(a, b):\n    return a / b if b else 0\n")
    commit_fix(str(cloned_repo), "fix/issue-5-x", "calc.py", "fix: resolve issue #5")

    log = subprocess.run(["git", "log", "-1", "--format=%an|%s"], cwd=cloned_repo,
                         capture_output=True, text=True, check=True).stdout.strip()
    assert log == "Autonomous Bug Fixer|fix: resolve issue #5"


def test_commit_fix_refuses_to_open_an_empty_pr(cloned_repo):
    with pytest.raises(RuntimeError, match="did not change calc.py"):
        commit_fix(str(cloned_repo), "fix/issue-5-x", "calc.py", "fix: resolve issue #5")


def test_old_behaviour_would_have_failed_without_identity(cloned_repo):
    """Documents the original bug: a bare `git commit` fails with no identity."""
    (cloned_repo / "calc.py").write_text("changed\n")
    _git(cloned_repo, "add", "calc.py")
    res = subprocess.run(["git", "commit", "-m", "x"], cwd=cloned_repo, capture_output=True, text=True)
    assert res.returncode != 0 and "identity" in (res.stderr + res.stdout).lower()


def test_pr_body_variants():
    ok = build_pr_body(5, "t", "why", True, [])
    assert "✅ All tests passing" in ok

    known = build_pr_body(5, "t", "why", True, ["test_string_utils.py::test_reverse_string"])
    assert "No new test failures" in known and "`test_string_utils.py::test_reverse_string`" in known

    bad = build_pr_body(5, "t", "why", False, [])
    assert "still failing" in bad


def test_redact_removes_the_token_from_error_text():
    err = RuntimeError("git push https://ghp_SECRET123@github.com/o/r.git failed")
    assert "ghp_SECRET123" not in redact(err, "ghp_SECRET123")
    assert redact("nothing here", None) == "nothing here"
