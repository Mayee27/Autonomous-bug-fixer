"""
GitHub Tools
------------
All interactions with the GitHub API live here.
Keeps nodes clean — they just call these functions.
"""

import os
import re
import tempfile
from github import Github, GithubException
import git
import uuid


def parse_issue_url(url: str) -> tuple[str, str, int]:
    """
    Parse a GitHub issue URL into owner, repo, issue_number.
    e.g. https://github.com/pallets/flask/issues/5312
         → ("pallets", "flask", 5312)
    """
    pattern = r"github\.com/([^/]+)/([^/]+)/issues/(\d+)"
    match = re.search(pattern, url)
    if not match:
        raise ValueError(f"Invalid GitHub issue URL: {url}")
    owner, repo, number = match.groups()
    return owner, repo, int(number)


def fetch_issue(token: str, owner: str, repo: str, issue_number: int) -> dict:
    """
    Fetch issue title, body, and labels from GitHub API.
    Returns a dict with issue details.
    """
    g = Github(token)
    repository = g.get_repo(f"{owner}/{repo}")
    issue = repository.get_issue(issue_number)

    return {
        "title": issue.title,
        "body": issue.body or "",
        "labels": [label.name for label in issue.labels],
        "state": issue.state,
    }


def clone_repo(token: str, owner: str, repo: str, target_dir: str = None) -> str:
    """
    Clone the repository to a local temp directory.
    Returns the path where it was cloned.
    """
    if target_dir is None:
        import shutil
        target_dir = os.path.join(tempfile.gettempdir(), f"bugfix_{repo}_{uuid.uuid4().hex[:8]}")
        if os.path.exists(target_dir):
            shutil.rmtree(target_dir)
        os.makedirs(target_dir)

    clone_url = f"https://{token}@github.com/{owner}/{repo}.git"

    print(f"  📥 Cloning {owner}/{repo} into {target_dir}...")
    git.Repo.clone_from(clone_url, target_dir, depth=1)  # shallow clone for speed
    print(f"  ✅ Cloned successfully")

    return target_dir


def get_file_tree(repo_path: str, max_files: int = 100) -> str:
    """
    Walk the repo and return a string file tree.
    Skips common non-essential directories.
    """
    skip_dirs = {
        ".git", "node_modules", "__pycache__", ".venv", "venv",
        "env", "dist", "build", ".next", "coverage", ".pytest_cache"
    }
    skip_extensions = {
        ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico",
        ".lock", ".sum", ".pdf", ".zip", ".tar"
    }

    lines = []
    file_count = 0

    for root, dirs, files in os.walk(repo_path):
        # Remove skipped dirs in-place so os.walk skips them
        dirs[:] = [d for d in dirs if d not in skip_dirs]

        rel_root = os.path.relpath(root, repo_path)
        level = rel_root.count(os.sep)
        indent = "  " * level

        if rel_root != ".":
            lines.append(f"{indent}{os.path.basename(root)}/")

        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext not in skip_extensions:
                file_indent = "  " * (level + 1)
                lines.append(f"{file_indent}{file}")
                file_count += 1
                if file_count >= max_files:
                    lines.append(f"  ... (truncated, {max_files}+ files)")
                    return "\n".join(lines)

    return "\n".join(lines)


def read_file(repo_path: str, relative_path: str) -> str:
    """
    Read a file from the cloned repo.
    Returns the file content as a string.
    """
    full_path = os.path.join(repo_path, relative_path)
    try:
        with open(full_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except FileNotFoundError:
        return f"[File not found: {relative_path}]"


def write_file(repo_path: str, relative_path: str, content: str):
    """
    Write fixed code back to the file.
    """
    full_path = os.path.join(repo_path, relative_path)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)


def redact(text, token) -> str:
    """Remove the GitHub token from text before it is shown or logged."""
    text = str(text)
    return text.replace(token, "***") if token else text


def commit_fix(repo_path: str, branch_name: str, buggy_file: str, message: str) -> None:
    """
    Create a branch and commit the fixed file.

    - Sets a git identity inside the cloned repo. A fresh server (Render, Docker,
      CI) has none, and `git commit` then fails with "Author identity unknown".
    - Raises if the fix changed nothing, instead of silently pushing an empty
      branch (GitHub then refuses the PR with "No commits between ...").
    """
    repo_git = git.Repo(repo_path)
    with repo_git.config_writer() as cfg:
        cfg.set_value("user", "name", "Autonomous Bug Fixer")
        cfg.set_value("user", "email", "bugfixer@users.noreply.github.com")

    repo_git.git.checkout("-b", branch_name)
    repo_git.git.add(buggy_file)
    if not repo_git.git.diff("--cached", "--name-only").strip():
        raise RuntimeError(
            f"The fix did not change {buggy_file}, so there is nothing to open a PR for."
        )
    repo_git.git.commit("-m", message)


def build_pr_body(issue_number, issue_title, fix_explanation, tests_passed, known_failures=None) -> str:
    known_failures = known_failures or []
    if tests_passed and known_failures:
        listed = "\n".join(f"- `{t}`" for t in known_failures)
        test_status = (
            "✅ No new test failures.\n\n"
            "These tests were already failing **before** this change and are unrelated to it:\n"
            f"{listed}"
        )
    elif tests_passed:
        test_status = "✅ All tests passing"
    else:
        test_status = "⚠️ Some tests still failing — review needed"

    return f"""## 🤖 Automated Bug Fix

**Fixes:** #{issue_number} — {issue_title}

### What was the bug?
{fix_explanation}

### Test Status
{test_status}

---
*This PR was automatically generated by the Autonomous Bug Fixer agent.*
"""


def create_branch_and_pr(
    token: str,
    owner: str,
    repo: str,
    repo_path: str,
    branch_name: str,
    buggy_file: str,
    fixed_code: str,
    issue_number: int,
    issue_title: str,
    fix_explanation: str,
    tests_passed: bool,
    known_failures=None,
) -> str:
    """
    1. Creates a new branch
    2. Commits the fixed file
    3. Pushes the branch
    4. Opens a Pull Request
    Returns the PR URL.
    """
    # Write the fix to disk
    write_file(repo_path, buggy_file, fixed_code)

    commit_fix(repo_path, branch_name, buggy_file, f"fix: resolve issue #{issue_number}")

    repo_git = git.Repo(repo_path)
    origin_url = f"https://{token}@github.com/{owner}/{repo}.git"
    repo_git.git.push(origin_url, branch_name, force=True)

    # Open PR via GitHub API
    g = Github(token)
    github_repo = g.get_repo(f"{owner}/{repo}")

    pr_body = build_pr_body(issue_number, issue_title, fix_explanation, tests_passed, known_failures)

    try:
        pr = github_repo.create_pull(
            title=f"fix: resolve #{issue_number} - {issue_title[:60]}",
            body=pr_body,
            head=branch_name,
            base=github_repo.default_branch,
        )
    except GithubException as e:
        if e.status == 422:
            # Re-running on the same issue: the PR may already exist.
            existing = list(github_repo.get_pulls(state="open", head=f"{owner}:{branch_name}"))
            if existing:
                return existing[0].html_url
        raise

    return pr.html_url
