"""
Node 2: Codebase Explorer
-------------------------
Clones the repository and uses the LLM to identify
which files are most likely related to the bug.
"""

from config import get_llm
from state import BugFixerState
from tools.github_tools import clone_repo, get_file_tree
from tools.llm_utils import extract_json, find_file_paths

llm = get_llm()


def codebase_explorer_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : repo_owner, repo_name, github_token, issue_title, issue_body
    OUTPUT: repo_local_path, file_tree, relevant_files
    """
    print("\n" + "="*60)
    print("🔍 STEP 2: Exploring Codebase")
    print("="*60)

    try:
        # Clone the repo locally
        repo_path = clone_repo(
            token=state["github_token"],
            owner=state["repo_owner"],
            repo=state["repo_name"],
        )

        # Get the file tree
        file_tree = get_file_tree(repo_path)
        print(f"  📁 File tree built ({len(file_tree.splitlines())} entries)")

        # Ask LLM which files are most relevant to this bug
        prompt = f"""You are analyzing a codebase to find files related to a bug.

Bug Issue Title: {state['issue_title']}
Bug Description: {state['issue_body'][:1000]}

Repository file structure:
{file_tree}

List the TOP 5 files most likely to contain the bug.
Return ONLY a JSON array of relative file paths, nothing else.
Example: ["src/auth/login.py", "src/utils/validators.py"]

Pick files that are most directly related to the bug description.
Do NOT include test files, config files, or documentation."""

        response = llm.invoke(prompt)

        try:
            relevant_files = extract_json(response.content)
            if not isinstance(relevant_files, list):
                raise ValueError("expected a JSON list of file paths")
        except ValueError:
            # Fallback: extract anything that looks like a source file path
            relevant_files = find_file_paths(response.content)

        print(f"  📌 Relevant files identified:")
        for f in relevant_files:
            print(f"     - {f}")

        return {
            **state,
            "repo_local_path": repo_path,
            "file_tree": file_tree,
            "relevant_files": relevant_files,
        }

    except Exception as e:
        print(f"  ❌ Error exploring codebase: {e}")
        return {
            **state,
            "error_message": str(e),
            "is_finished": True,
        }