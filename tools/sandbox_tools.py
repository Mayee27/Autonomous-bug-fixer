"""
Sandbox Tools
-------------
Runs the target repo's tests with the cloned repo as the working directory.

NOTE: this is NOT a security sandbox. The tests run as a normal subprocess on
the host, so only point the agent at repositories you trust. Isolating this in
a container (no network, resource limits) is on the roadmap.
"""

import os
import subprocess


def detect_test_command(repo_path: str) -> str:
    """
    Auto-detect what test command to use based on what's in the repo.
    Returns the test command string.
    """
    # Python projects
    if os.path.exists(os.path.join(repo_path, "pytest.ini")) or \
       os.path.exists(os.path.join(repo_path, "setup.cfg")) or \
       os.path.exists(os.path.join(repo_path, "pyproject.toml")):
        return "pytest --tb=short -q"

    if os.path.exists(os.path.join(repo_path, "tests")) or \
       os.path.exists(os.path.join(repo_path, "test")):
        return "pytest --tb=short -q"

    # Node.js projects
    if os.path.exists(os.path.join(repo_path, "package.json")):
        return "npm test"

    # Default fallback
    return "pytest --tb=short -q"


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
            "passed": passed,
            "returncode": result.returncode,
        }

    except subprocess.TimeoutExpired:
        return {
            "output": f"[TIMEOUT] Tests exceeded {timeout}s limit",
            "passed": False,
            "returncode": -1,
        }
    except FileNotFoundError as e:
        return {
            "output": f"[ERROR] Test command not found: {e}",
            "passed": False,
            "returncode": -1,
        }
    except Exception as e:
        return {
            "output": f"[ERROR] Unexpected error: {e}",
            "passed": False,
            "returncode": -1,
        }