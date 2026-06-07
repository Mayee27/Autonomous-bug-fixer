"""
Autonomous Bug Fixer - Main Entry Point
========================================
Paste a GitHub issue URL → AI reads the issue, explores the codebase,
finds the bug, writes a fix, runs tests, self-corrects, opens a PR.

Usage:
    python main.py
    python main.py --issue https://github.com/owner/repo/issues/42
"""

import os
import sys
import argparse
from dotenv import load_dotenv

load_dotenv()


def validate_env():
    """Check required env vars are set."""
    missing = []
    if not os.getenv("GROQ_API_KEY"):
        missing.append("GROQ_API_KEY")
    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        print("   Copy .env.example to .env and fill in your keys.")
        sys.exit(1)


def run(issue_url: str, github_token: str):
    """Run the full bug fixing pipeline."""
    from graph import build_graph

    print("\n" + "🤖 " + "="*56)
    print("   AUTONOMOUS BUG FIXER")
    print("   " + "="*56)
    print(f"   Issue: {issue_url}")
    print("🤖 " + "="*56)

    # Build the LangGraph
    app = build_graph()

    # Initial state — only fill in what we know at the start
    initial_state = {
        "github_issue_url": issue_url,
        "github_token": github_token,
        "issue_number": 0,
        "issue_title": "",
        "issue_body": "",
        "repo_owner": "",
        "repo_name": "",
        "repo_full_name": "",
        "repo_local_path": "",
        "file_tree": "",
        "relevant_files": [],
        "buggy_file": "",
        "buggy_file_content": "",
        "bug_explanation": "",
        "bug_line_numbers": "",
        "fixed_code": "",
        "fix_explanation": "",
        "fix_attempts": 0,
        "test_output": "",
        "tests_passed": False,
        "test_command": "",
        "pr_url": "",
        "branch_name": "",
        "error_message": "",
        "is_finished": False,
    }

    # Run the graph — it flows through all 7 nodes automatically
    final_state = app.invoke(initial_state)

    # ── Summary ──────────────────────────────────────────
    print("\n" + "="*60)
    print("📊 FINAL SUMMARY")
    print("="*60)

    if final_state.get("error_message"):
        print(f"❌ Error occurred: {final_state['error_message']}")

    if final_state.get("pr_url"):
        print(f"✅ Pull Request: {final_state['pr_url']}")
    else:
        print(f"⚠️  No PR opened. Fix is at: {final_state.get('repo_local_path', 'unknown')}")

    print(f"🧪 Tests passed : {final_state.get('tests_passed', False)}")
    print(f"🔄 Fix attempts : {final_state.get('fix_attempts', 0)}")
    print(f"🐛 Bug was in   : {final_state.get('buggy_file', 'unknown')}")
    print(f"💬 Fix summary  : {final_state.get('fix_explanation', '')[:150]}")
    print("="*60 + "\n")

    return final_state


def main():
    validate_env()

    parser = argparse.ArgumentParser(description="Autonomous Bug Fixer")
    parser.add_argument("--issue", help="GitHub issue URL", default=None)
    parser.add_argument("--token", help="GitHub token (or set GITHUB_TOKEN in .env)", default=None)
    args = parser.parse_args()

    # Get GitHub token
    github_token = args.token or os.getenv("GITHUB_TOKEN")
    if not github_token:
        print("\n⚠️  No GitHub token found.")
        print("   Set GITHUB_TOKEN in .env or pass --token flag")
        print("   Get one at: https://github.com/settings/tokens")
        print("   Required scopes: repo (full)\n")
        github_token = input("Enter GitHub token: ").strip()

    # Get issue URL
    if args.issue:
        issue_url = args.issue
    else:
        print("\nExample: https://github.com/pallets/flask/issues/5312\n")
        issue_url = input("Enter GitHub issue URL: ").strip()

    run(issue_url, github_token)


if __name__ == "__main__":
    main()