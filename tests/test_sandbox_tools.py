import sys

from tools.sandbox_tools import detect_test_command, run_tests


def test_detects_node_project(tmp_path):
    (tmp_path / "package.json").write_text("{}")
    assert detect_test_command(str(tmp_path)) == "npm test"


def test_detects_python_project_by_config_and_by_tests_dir(tmp_path):
    (tmp_path / "pyproject.toml").write_text("")
    assert detect_test_command(str(tmp_path)).startswith("pytest")

    other = tmp_path / "other"
    (other / "tests").mkdir(parents=True)
    assert detect_test_command(str(other)).startswith("pytest")


def test_defaults_to_pytest(tmp_path):
    assert detect_test_command(str(tmp_path)).startswith("pytest")


def _script(tmp_path, name, body):
    path = tmp_path / name
    path.write_text(body)
    return f"{sys.executable} {path}"


def test_run_tests_reports_pass_and_fail(tmp_path):
    ok = run_tests(str(tmp_path), _script(tmp_path, "ok.py", "print('fine')"))
    assert ok["passed"] is True and ok["returncode"] == 0
    assert "fine" in ok["output"]

    bad = run_tests(str(tmp_path), _script(tmp_path, "bad.py", "raise SystemExit(3)"))
    assert bad["passed"] is False and bad["returncode"] == 3


def test_run_tests_handles_missing_command(tmp_path):
    res = run_tests(str(tmp_path), "definitely-not-a-real-command")
    assert res["passed"] is False and "not found" in res["output"]


def test_run_tests_times_out(tmp_path):
    slow = _script(tmp_path, "slow.py", "import time; time.sleep(10)")
    res = run_tests(str(tmp_path), slow, timeout=1)
    assert res["passed"] is False and "TIMEOUT" in res["output"]


def test_run_tests_truncates_huge_output(tmp_path):
    loud = _script(tmp_path, "loud.py", "print('x' * 10000)")
    res = run_tests(str(tmp_path), loud)
    assert len(res["output"]) <= 3000
