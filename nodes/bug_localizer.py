"""
Node 3: Bug Localizer
---------------------
Reads each relevant file and asks the LLM to pinpoint
exactly where the bug is and why it causes the issue.
"""

import os
from langchain_groq import ChatGroq
from state import BugFixerState
from tools.github_tools import read_file

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


def bug_localizer_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : relevant_files, repo_local_path, issue_title, issue_body
    OUTPUT: buggy_file, buggy_file_content, bug_explanation, bug_line_numbers
    """
    print("\n" + "="*60)
    print("🎯 STEP 3: Localizing the Bug")
    print("="*60)

    repo_path = state["repo_local_path"]
    relevant_files = state["relevant_files"]

    if not relevant_files:
        return {
            **state,
            "error_message": "No relevant files found to analyze.",
            "is_finished": True,
        }

    # Read all relevant file contents
    files_content = ""
    for rel_path in relevant_files[:5]:  # limit to 5 files
        content = read_file(repo_path, rel_path)
        # Truncate large files to stay within context limits
        if len(content) > 2000:
            content = content[:2000] + "\n... [truncated]"
        files_content += f"\n\n--- FILE: {rel_path} ---\n{content}"

    prompt = f"""You are a senior software engineer debugging a reported issue.

Issue Title: {state['issue_title']}
Issue Description: {state['issue_body'][:800]}

Here are the relevant files:
{files_content}

Analyze the code and respond with ONLY a JSON object:
{{
  "buggy_file": "relative/path/to/the/file/with/the/bug",
  "bug_explanation": "Clear explanation of what the bug is and why it causes the issue",
  "bug_line_numbers": "approximate line range, e.g. lines 45-52",
  "confidence": "high/medium/low"
}}

Be specific. Point to the exact file that needs to be changed."""

    try:
        response = llm.invoke(prompt)
        import json

        content = response.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()
        result = json.loads(content)

        buggy_file = result.get("buggy_file", relevant_files[0])
        bug_explanation = result.get("bug_explanation", "")
        bug_line_numbers = result.get("bug_line_numbers", "unknown")
        confidence = result.get("confidence", "medium")

        # Read the full buggy file content
        buggy_file_content = read_file(repo_path, buggy_file)

        print(f"  🐛 Buggy file : {buggy_file}")
        print(f"  📍 Lines      : {bug_line_numbers}")
        print(f"  🎯 Confidence : {confidence}")
        print(f"  💬 Explanation: {bug_explanation[:100]}...")

        return {
            **state,
            "buggy_file": buggy_file,
            "buggy_file_content": buggy_file_content,
            "bug_explanation": bug_explanation,
            "bug_line_numbers": bug_line_numbers,
        }

    except Exception as e:
        print(f"  ❌ Error localizing bug: {e}")
        # Fallback to first relevant file
        buggy_file = relevant_files[0]
        return {
            **state,
            "buggy_file": buggy_file,
            "buggy_file_content": read_file(repo_path, buggy_file),
            "bug_explanation": "Could not precisely localize — attempting fix based on issue description.",
            "bug_line_numbers": "unknown",
        }