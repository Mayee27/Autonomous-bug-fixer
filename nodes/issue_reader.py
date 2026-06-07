"""
Node 1: Issue Reader
--------------------
Fetches the GitHub issue and extracts all relevant info.
This is always the FIRST node that runs.
"""

from state import BugFixerState
from tools.github_tools import parse_issue_url, fetch_issue


def issue_reader_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : github_issue_url, github_token
    OUTPUT: issue_number, issue_title, issue_body,
            repo_owner, repo_name, repo_full_name
    """
    print("\n" + "="*60)
    print("📋 STEP 1: Reading GitHub Issue")
    print("="*60)

    url = state["github_issue_url"]
    token = state["github_token"]

    try:
        # Parse URL → owner, repo, issue number
        owner, repo, issue_number = parse_issue_url(url)
        print(f"  🔗 Repo  : {owner}/{repo}")
        print(f"  🐛 Issue : #{issue_number}")

        # Fetch issue details from GitHub API
        issue = fetch_issue(token, owner, repo, issue_number)
        print(f"  📝 Title : {issue['title']}")
        print(f"  🏷️  Labels: {', '.join(issue['labels']) or 'none'}")

        return {
            **state,
            "issue_number": issue_number,
            "issue_title": issue["title"],
            "issue_body": issue["body"],
            "repo_owner": owner,
            "repo_name": repo,
            "repo_full_name": f"{owner}/{repo}",
            "fix_attempts": 0,
            "is_finished": False,
            "error_message": "",
        }

    except Exception as e:
        print(f"  ❌ Error reading issue: {e}")
        return {
            **state,
            "error_message": str(e),
            "is_finished": True,
        }