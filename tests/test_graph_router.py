# Import the module, not the function: a bare name starting with test_ in this
# file would be collected by pytest as if it were a test.
import graph

MAX_FIX_ATTEMPTS = graph.MAX_FIX_ATTEMPTS


def test_router_opens_pr_when_tests_pass():
    assert graph.test_result_router({"tests_passed": True, "fix_attempts": 1}) == "pr_opener"


def test_router_retries_when_tests_fail_and_attempts_remain():
    state = {"tests_passed": False, "fix_attempts": 1}
    assert graph.test_result_router(state) == "fix_rewriter"


def test_router_gives_up_at_max_attempts():
    state = {"tests_passed": False, "fix_attempts": MAX_FIX_ATTEMPTS}
    assert graph.test_result_router(state) == "pr_opener"


def test_router_stops_on_error_even_if_attempts_remain():
    state = {"tests_passed": False, "fix_attempts": 1, "error_message": "boom"}
    assert graph.test_result_router(state) == "pr_opener"


def test_router_stops_when_already_finished():
    assert graph.test_result_router({"is_finished": True}) == "pr_opener"


def test_graph_compiles_with_all_seven_nodes():
    nodes = set(graph.build_graph().get_graph().nodes)
    expected = {
        "issue_reader", "codebase_explorer", "bug_localizer",
        "fix_writer", "test_runner", "fix_rewriter", "pr_opener",
    }
    assert expected <= nodes
