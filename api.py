"""
Phase 2 Backend — FastAPI
--------------------------
Exposes the bug fixer agent as an API.
Uses Server-Sent Events (SSE) to stream live progress
to the React frontend in real time.
"""

import os
import sys
import json
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Add parent directory to path so we can import the agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI(title="Autonomous Bug Fixer API")

# Allow React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "https://autonomous-bug-fixer-1.onrender.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class FixRequest(BaseModel):
    issue_url: str
    github_token: str


# ─────────────────────────────────────────────
# SSE Event builder
# ─────────────────────────────────────────────
def make_event(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event string."""
    return f"data: {json.dumps({'type': event_type, **data})}\n\n"


# ─────────────────────────────────────────────
# Streaming generator — runs the agent and
# yields progress events to the frontend
# ─────────────────────────────────────────────
async def run_agent_stream(issue_url: str, github_token: str) -> AsyncGenerator[str, None]:
    """
    Runs the bug fixer agent step by step.
    Yields SSE events for each step so the UI updates live.
    """
    from nodes.issue_reader import issue_reader_node
    from nodes.codebase_explorer import codebase_explorer_node
    from nodes.bug_localizer import bug_localizer_node
    from nodes.fix_writer import fix_writer_node
    from nodes.test_runner import test_runner_node
    from nodes.fix_rewriter import fix_rewriter_node
    from nodes.pr_opener import pr_opener_node

    from graph import MAX_FIX_ATTEMPTS as MAX_ATTEMPTS  # single source of truth

    # Initial state
    state = {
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

    try:
        # ── Step 1: Read Issue ──────────────────────────
        yield make_event("step_start", {"step": 1, "title": "Reading GitHub Issue"})
        await asyncio.sleep(0.1)
        state = await asyncio.to_thread(issue_reader_node, state)

        if state.get("error_message"):
            yield make_event("error", {"message": state["error_message"]})
            return

        yield make_event("step_done", {
            "step": 1,
            "data": {
                "title": state["issue_title"],
                "repo": state["repo_full_name"],
                "issue_number": state["issue_number"],
            }
        })

        # ── Step 2: Explore Codebase ────────────────────
        yield make_event("step_start", {"step": 2, "title": "Exploring Codebase"})
        await asyncio.sleep(0.1)
        state = await asyncio.to_thread(codebase_explorer_node, state)

        if state.get("error_message"):
            yield make_event("error", {"message": state["error_message"]})
            return

        yield make_event("step_done", {
            "step": 2,
            "data": {"relevant_files": state["relevant_files"]}
        })

        # ── Step 3: Localize Bug ────────────────────────
        yield make_event("step_start", {"step": 3, "title": "Localizing the Bug"})
        await asyncio.sleep(0.1)
        state = await asyncio.to_thread(bug_localizer_node, state)

        yield make_event("step_done", {
            "step": 3,
            "data": {
                "buggy_file": state["buggy_file"],
                "bug_explanation": state["bug_explanation"],
                "bug_line_numbers": state["bug_line_numbers"],
            }
        })

        # ── Step 4: Write Fix ───────────────────────────
        yield make_event("step_start", {"step": 4, "title": "Writing the Fix"})
        await asyncio.sleep(0.1)
        state = await asyncio.to_thread(fix_writer_node, state)

        yield make_event("step_done", {
            "step": 4,
            "data": {
                "fix_explanation": state["fix_explanation"],
                "fixed_code": state["fixed_code"][:500],
            }
        })

        # ── Step 5: Run Tests + Self-Correction Loop ────
        for attempt in range(MAX_ATTEMPTS):
            yield make_event("step_start", {
                "step": 5,
                "title": f"Running Tests (attempt {attempt + 1}/{MAX_ATTEMPTS})"
            })
            await asyncio.sleep(0.1)
            state = await asyncio.to_thread(test_runner_node, state)

            yield make_event("step_done", {
                "step": 5,
                "data": {
                    "tests_passed": state["tests_passed"],
                    "test_output": state["test_output"][:400],
                }
            })

            if state["tests_passed"]:
                break

            if attempt < MAX_ATTEMPTS - 1:
                yield make_event("step_start", {
                    "step": 6,
                    "title": f"Self-Correcting Fix (attempt {attempt + 2})"
                })
                await asyncio.sleep(0.1)
                state = await asyncio.to_thread(fix_rewriter_node, state)
                yield make_event("step_done", {
                    "step": 6,
                    "data": {"fix_explanation": state["fix_explanation"]}
                })

        # ── Step 7: Open PR ─────────────────────────────
        yield make_event("step_start", {"step": 7, "title": "Opening Pull Request"})
        await asyncio.sleep(0.1)
        state = await asyncio.to_thread(pr_opener_node, state)

        yield make_event("complete", {
            "pr_url": state.get("pr_url", ""),
            "tests_passed": state.get("tests_passed", False),
            "fix_attempts": state.get("fix_attempts", 0),
            "buggy_file": state.get("buggy_file", ""),
            "bug_explanation": state.get("bug_explanation", ""),
            "fix_explanation": state.get("fix_explanation", ""),
            "error": state.get("error_message", ""),
            "known_failures": state.get("known_failures", []),
        })

    except Exception as e:
        message = str(e).replace(github_token, "***") if github_token else str(e)
        yield make_event("error", {"message": message})


# ─────────────────────────────────────────────
# API Routes
# ─────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/fix")
async def fix_bug(req: FixRequest):
    """
    Main endpoint — streams live progress via SSE.
    The React frontend connects here and receives events.
    """
    if not req.issue_url or not req.github_token:
        raise HTTPException(status_code=400, detail="issue_url and github_token are required")

    return StreamingResponse(
        run_agent_stream(req.issue_url, req.github_token),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)