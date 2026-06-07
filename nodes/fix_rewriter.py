"""
Node 6: Fix Rewriter
---------------------
Called when tests FAIL.
Reads the test failure output + previous fix and writes
a better fix. This is the self-correction loop.
Max 3 attempts total before giving up.
"""

from langchain_groq import ChatGroq
from state import BugFixerState
from tools.github_tools import write_file

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)


def fix_rewriter_node(state: BugFixerState) -> BugFixerState:
    """
    INPUT : fixed_code, test_output, bug_explanation, fix_attempts
    OUTPUT: fixed_code (updated), fix_explanation (updated)
    """
    attempt = state.get("fix_attempts", 1)
    print("\n" + "="*60)
    print(f"🔄 SELF-CORRECTION: Attempt {attempt + 1}/3")
    print("="*60)

    prompt = f"""You are fixing a bug, but your previous fix caused test failures.

Original issue: {state['issue_title']}
Bug explanation: {state['bug_explanation']}

Your previous fix (the CURRENT file content):
```
{state['fixed_code'][:3000]}
```

Test failure output:
```
{state['test_output'][:1500]}
```

Analyze WHY the tests are failing and write an improved fix.

Rules:
1. Fix the ORIGINAL bug AND make the failing tests pass
2. Return the COMPLETE file content
3. Don't break any previously passing tests

Respond with ONLY a JSON object:
{{
  "fixed_code": "complete fixed file content",
  "fix_explanation": "what you changed this time and why"
}}"""

    try:
        response = llm.invoke(prompt)
        import json

        content = response.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()
        result = json.loads(content, strict=False)

        fixed_code = result.get("fixed_code", state["fixed_code"])
        fix_explanation = result.get("fix_explanation", "")

        print(f"  ✅ Rewrite complete ({len(fixed_code)} chars)")
        print(f"  💬 {fix_explanation[:120]}...")

        # Write to disk
        write_file(state["repo_local_path"], state["buggy_file"], fixed_code)
        print(f"  💾 Updated fix written to disk")

        return {
            **state,
            "fixed_code": fixed_code,
            "fix_explanation": fix_explanation,
            "fix_attempts": attempt + 1,
        }

    except Exception as e:
        print(f"  ❌ Rewrite failed: {e}")
        return {
            **state,
            "error_message": str(e),
            "fix_attempts": attempt + 1,
        }