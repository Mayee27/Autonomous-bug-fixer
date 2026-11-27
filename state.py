from typing import TypedDict, List, Optional


class BugFixerState(TypedDict):
    """
    Shared memory across every node.
    Every agent reads from and writes to this single object.
    Think of it as the 'brain' of the system.
    """

    # ── Input ──────────────────────────────────────────
    github_issue_url: str           # e.g. https://github.com/owner/repo/issues/42
    github_token: str               # GitHub personal access token

    # ── Issue details (filled by Issue Reader) ─────────
    issue_number: int
    issue_title: str
    issue_body: str
    repo_owner: str
    repo_name: str
    repo_full_name: str             # owner/repo

    # ── Codebase (filled by Codebase Explorer) ─────────
    repo_local_path: str            # where we cloned the repo
    file_tree: str                  # string representation of file structure
    relevant_files: List[str]       # files likely related to the bug

    # ── Bug location (filled by Bug Localizer) ──────────
    buggy_file: str                 # relative path to the buggy file
    buggy_file_content: str         # full content of the buggy file
    bug_explanation: str            # LLM's explanation of what the bug is
    bug_line_numbers: str           # approximate line range

    # ── Fix (filled by Fix Writer / Fix Rewriter) ───────
    fixed_code: str                 # the new file content after fix
    fix_explanation: str            # why this fix works
    fix_attempts: int               # how many times we've tried to fix

    # ── Test results (filled by Test Runner) ────────────
    test_output: str                # raw output from running tests
    tests_passed: bool              # True / False
    test_command: str               # e.g. "pytest" or "npm test"
    baseline_failures: List[str]    # tests already failing BEFORE the fix (not our fault)
    known_failures: List[str]       # of those, the ones still failing after the fix

    # ── PR (filled by PR Opener) ────────────────────────
    pr_url: str                     # URL of the opened PR
    branch_name: str                # e.g. fix/issue-42-login-crash

    # ── Meta ────────────────────────────────────────────
    error_message: str              # any error that occurred
    is_finished: bool               # True when done