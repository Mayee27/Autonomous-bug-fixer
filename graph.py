"""
Graph Builder
-------------
Wires all 7 nodes into a LangGraph StateGraph.
The router function controls the self-correction loop.

Flow:
  issue_reader
      ↓
  codebase_explorer
      ↓
  bug_localizer
      ↓
  fix_writer
      ↓
  test_runner
      ↓
  [router] ──── tests pass OR max attempts ──→ pr_opener → END
      ↓
  fix_rewriter ──────────────────────────────→ test_runner (loop)
"""

from langgraph.graph import StateGraph, END
from state import BugFixerState

from nodes.issue_reader import issue_reader_node
from nodes.codebase_explorer import codebase_explorer_node
from nodes.bug_localizer import bug_localizer_node
from nodes.fix_writer import fix_writer_node
from nodes.test_runner import test_runner_node
from nodes.fix_rewriter import fix_rewriter_node
from nodes.pr_opener import pr_opener_node

MAX_FIX_ATTEMPTS = 3


def test_result_router(state: BugFixerState) -> str:
    """
    After test_runner runs, decide what to do next:
    - Tests passed               → open the PR
    - Tests failed + attempts left → rewrite the fix
    - Tests failed + max attempts  → open PR anyway (with warning)
    - Error occurred             → open PR with what we have
    """
    if state.get("is_finished") or state.get("error_message"):
        return "pr_opener"

    tests_passed = state.get("tests_passed", False)
    fix_attempts = state.get("fix_attempts", 0)

    if tests_passed:
        print("\n  ✅ Tests passed — proceeding to open PR")
        return "pr_opener"

    if fix_attempts >= MAX_FIX_ATTEMPTS:
        print(f"\n  ⚠️  Max attempts ({MAX_FIX_ATTEMPTS}) reached — opening PR with best fix")
        return "pr_opener"

    print(f"\n  🔄 Tests failed — rewriting fix (attempt {fix_attempts}/{MAX_FIX_ATTEMPTS})")
    return "fix_rewriter"


def build_graph():
    graph = StateGraph(BugFixerState)

    # ── Register all nodes ──────────────────────────────
    graph.add_node("issue_reader", issue_reader_node)
    graph.add_node("codebase_explorer", codebase_explorer_node)
    graph.add_node("bug_localizer", bug_localizer_node)
    graph.add_node("fix_writer", fix_writer_node)
    graph.add_node("test_runner", test_runner_node)
    graph.add_node("fix_rewriter", fix_rewriter_node)
    graph.add_node("pr_opener", pr_opener_node)

    # ── Entry point ──────────────────────────────────────
    graph.set_entry_point("issue_reader")

    # ── Linear flow ──────────────────────────────────────
    graph.add_edge("issue_reader", "codebase_explorer")
    graph.add_edge("codebase_explorer", "bug_localizer")
    graph.add_edge("bug_localizer", "fix_writer")
    graph.add_edge("fix_writer", "test_runner")

    # ── Branching: the self-correction loop ──────────────
    graph.add_conditional_edges(
        "test_runner",
        test_result_router,
        {
            "pr_opener": "pr_opener",
            "fix_rewriter": "fix_rewriter",
        }
    )

    # ── Loop back: rewriter → test_runner ────────────────
    graph.add_edge("fix_rewriter", "test_runner")

    # ── Terminal ─────────────────────────────────────────
    graph.add_edge("pr_opener", END)

    return graph.compile()