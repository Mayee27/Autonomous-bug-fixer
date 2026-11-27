"""
Node 7: PR Opener
-----------------
The FINAL node (when fix is ready).
Creates a new branch, commits the fix, pushes it,
and opens a Pull Request on GitHub.
"""

from state import BugFixerState
from tools.github_tools import create_branch_and_pr, redact


def pr_opener_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : all state (buggy_file, fixed_code, issue details, etc.)
    OUTPUT: pr_url, branch_name, is_finished=True
    """
    print("\n" + "="*60)
    print("🚀 FINAL STEP: Opening Pull Request")
    print("="*60)

    # Create a clean branch name from the issue
    safe_title = state["issue_title"].lower()
    safe_title = "".join(c if c.isalnum() or c == " " else "" for c in safe_title)
    safe_title = "-".join(safe_title.split()[:5])  # max 5 words
    branch_name = f"fix/issue-{state['issue_number']}-{safe_title}"

    print(f"  🌿 Branch: {branch_name}")

    try:
        pr_url = create_branch_and_pr(
            token=state["github_token"],
            owner=state["repo_owner"],
            repo=state["repo_name"],
            repo_path=state["repo_local_path"],
            branch_name=branch_name,
            buggy_file=state["buggy_file"],
            fixed_code=state["fixed_code"],
            issue_number=state["issue_number"],
            issue_title=state["issue_title"],
            fix_explanation=state["fix_explanation"],
            tests_passed=state["tests_passed"],
            known_failures=state.get("known_failures", []),
        )

        print(f"\n  🎉 Pull Request opened!")
        print(f"  🔗 {pr_url}")

        return {
            **state,
            "pr_url": pr_url,
            "branch_name": branch_name,
            "is_finished": True,
        }

    except Exception as e:
        reason = redact(e, state.get("github_token"))
        print(f"  ❌ Failed to open PR: {reason}")
        print(f"  💡 Fix is ready locally at: {state['repo_local_path']}/{state['buggy_file']}")
        return {
            **state,
            "branch_name": branch_name,
            "error_message": reason,
            "is_finished": True,
        }