"""
Node 5: Test Runner
-------------------
Runs the existing test suite against the fixed code.
Detects whether tests pass or fail.
This result feeds into the router — pass → PR, fail → rewrite.
"""

from state import BugFixerState
from tools.sandbox_tools import detect_test_command, run_tests


def test_runner_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : repo_local_path, fixed_code (already written to disk)
    OUTPUT: test_output, tests_passed, test_command
    """
    print("\n" + "="*60)
    print("🧪 STEP 5: Running Tests")
    print("="*60)

    repo_path = state["repo_local_path"]

    # Auto-detect test command if not already set
    test_command = state.get("test_command") or detect_test_command(repo_path)
    print(f"  🔍 Detected test command: {test_command}")

    # Run the tests
    result = run_tests(repo_path, test_command, timeout=60)

    # Print a snippet of the output
    output_preview = result["output"][:400]
    print(f"\n  📄 Test output preview:\n  {output_preview}\n")

    return {
        **state,
        "test_output": result["output"],
        "tests_passed": result["passed"],
        "test_command": test_command,
    }