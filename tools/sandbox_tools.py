"""
Sandbox Tools
-------------
Runs the target repo's tests with the cloned repo as the working directory.

NOTE: this is NOT a security sandbox. The tests run as a normal subprocess on
the host, so only point the agent at repositories you trust. Isolating this in
a container (no network, resource limits) is on the roadmap.
"""

import os
import re
import subprocess

# --continue-on-collection-errors: without it pytest stops at the first import
# error and never runs the other tests, which hides what else is failing.
PYTEST_COMMAND = "pytest --tb=short -q --continue-on-collection-errors"


def detect_test_command(repo_path: str) -> str:
    """
    Auto-detect what test command to use based on what's in the repo.
    Returns the test command string.
    """
    # Python projects
    if os.path.exists(os.path.join(repo_path, "pytest.ini")) or \
       os.path.exists(os.path.join(repo_path, "setup.cfg")) or \
       os.path.exists(os.path.join(repo_path, "pyproject.toml")):
        return PYTEST_COMMAND

    if os.path.exists(os.path.join(repo_path, "tests")) or \
       os.path.exists(os.path.join(repo_path, "test")):
        return PYTEST_COMMAND

    # Node.js projects
    if os.path.exists(os.path.join(repo_path, "package.json")):
        return "npm test"

    # Default fallback
    return PYTEST_COMMAND


def run_tests(repo_path: str, test_command: str, timeout: int = 60) -> dict:
    """
    Run the test suite inside the repo directory.
    Returns dict with:
      - output: full stdout+stderr
      - passed: True if exit code is 0
      - returncode: raw exit code
    """
    print(f"  🧪 Running: {test_command}")

    try:
        result = subprocess.run(
            test_command.split(),
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        output = result.stdout + result.stderr
        passed = result.returncode == 0

        if passed:
            print(f"  ✅ Tests passed!")
        else:
            print(f"  ❌ Tests failed (exit code {result.returncode})")

        return {
            "output": output[:3000],   # cap at 3000 chars to stay within LLM context
            "full_output": output[:200000],  # for parsing; the summary is at the END
            "passed": passed,
            "returncode": result.returncode,
        }

    except subprocess.TimeoutExpired:
        return {
            "output": f"[TIMEOUT] Tests exceeded {timeout}s limit",
            "full_output": "",
            "passed": False,
            "returncode": -1,
        }
    except FileNotFoundError as e:
        return {
            "output": f"[ERROR] Test command not found: {e}",
            "full_output": "",
            "passed": False,
            "returncode": -1,
        }
    except Exception as e:
        return {
            "output": f"[ERROR] Unexpected error: {e}",
            "full_output": "",
            "passed": False,
            "returncode": -1,
        }

def parse_failures(output: str) -> list:
    """
    Names of failing tests from pytest's "short test summary", e.g.
      ['test_string_utils.py::test_reverse_string', 'test_calculator.py']
    Collection errors (like an import crash) are listed by file name.
    """
    found = []
    for line in (output or "").splitlines():
        m = re.match(r"^(FAILED|ERROR)\s+(\S+)", line)
        if m and m.group(2) not in found:
            found.append(m.group(2))
    return found


def judge_results(returncode_passed: bool, failures: list, baseline: list) -> dict:
    """
    Decide whether the fix worked, ignoring tests that were ALREADY failing
    before the agent changed anything.

      passed   - everything passes, OR nothing new broke and at least one
                 previously failing test now passes.
      known    - tests still failing that were failing before (unrelated)
      new      - tests that fail now but passed before (the agent broke them)
      fixed    - tests that failed before and pass now
    """
    baseline = baseline or []
    new = [f for f in failures if f not in baseline]
    fixed = [f for f in baseline if f not in failures]
    known = [f for f in failures if f in baseline]

    if returncode_passed:
        passed = True
    else:
        passed = bool(failures) and not new and bool(fixed)

    return {"passed": passed, "new": new, "fixed": fixed, "known": known if passed else []}
