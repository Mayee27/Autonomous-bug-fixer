"""
Node 4: Fix Writer
------------------
Takes the buggy file + bug explanation and rewrites
the file with the fix applied.
This is the core "coding" agent.
"""

from langchain_groq import ChatGroq
from state import BugFixerState

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


def fix_writer_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : buggy_file, buggy_file_content, bug_explanation,
            issue_title, issue_body
    OUTPUT: fixed_code, fix_explanation
    """
    print("\n" + "="*60)
    print("🔧 STEP 4: Writing the Fix")
    print("="*60)

    prompt = f"""You are an expert software engineer fixing a bug.

Issue: {state['issue_title']}
Description: {state['issue_body'][:600]}

Bug explanation: {state['bug_explanation']}
Bug location: {state['buggy_file']} (around {state['bug_line_numbers']})

Current file content:
```
{state['buggy_file_content'][:4000]}
```

Write the COMPLETE fixed version of this file.
Rules:
1. Fix ONLY the bug — do not refactor or change unrelated code
2. Return the COMPLETE file content, not just the changed lines
3. Add a brief comment near the fix explaining what you changed
4. Preserve all existing imports, functions, and logic

Respond with ONLY a JSON object:
{{
  "fixed_code": "complete fixed file content here",
  "fix_explanation": "one paragraph explaining what you changed and why"
}}"""

    try:
        response = llm.invoke(prompt)
        import json

        content = response.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()
        # Fix control characters in JSON
        import re
        result = json.loads(content, strict=False)

        fixed_code = result.get("fixed_code", "")
        fix_explanation = result.get("fix_explanation", "")

        print(f"  ✅ Fix written ({len(fixed_code)} chars)")
        print(f"  💬 {fix_explanation[:120]}...")

        # Write the fix to disk immediately
        from tools.github_tools import write_file
        write_file(state["repo_local_path"], state["buggy_file"], fixed_code)
        print(f"  💾 Fix written to disk: {state['buggy_file']}")

        return {
            **state,
            "fixed_code": fixed_code,
            "fix_explanation": fix_explanation,
            "fix_attempts": state.get("fix_attempts", 0) + 1,
        }

    except Exception as e:
        print(f"  ❌ Error writing fix: {e}")
        return {
            **state,
            "error_message": str(e),
            "fixed_code": state["buggy_file_content"],  # fallback to original
            "fix_explanation": f"Fix generation failed: {e}",
            "fix_attempts": state.get("fix_attempts", 0) + 1,
        }