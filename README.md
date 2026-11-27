# 🤖 Autonomous Bug Fixer

[![CI](https://github.com/Mayee27/Autonomous-bug-fixer/actions/workflows/ci.yml/badge.svg)](https://github.com/Mayee27/Autonomous-bug-fixer/actions/workflows/ci.yml)

A LangGraph-powered agent that reads a GitHub issue, finds the bug in the codebase, writes a fix, runs tests, self-corrects if needed, and opens a Pull Request — fully autonomously.

---

## 🎬 Demo

```bash
python main.py --issue https://github.com/your-org/your-repo/issues/42
```

```
🤖 ============================================================
   AUTONOMOUS BUG FIXER
   ============================================================
   Issue: https://github.com/your-org/repo/issues/42

============================================================
📋 STEP 1: Reading GitHub Issue
  🔗 Repo  : your-org/repo
  🐛 Issue : #42
  📝 Title : Login crashes with special characters in email

============================================================
🔍 STEP 2: Exploring Codebase
  📥 Cloning your-org/repo...
  📌 Relevant files: src/auth/login.py, src/utils/validators.py

============================================================
🎯 STEP 3: Localizing the Bug
  🐛 Buggy file : src/auth/validators.py
  📍 Lines      : 34-41
  🎯 Confidence : high

============================================================
🔧 STEP 4: Writing the Fix
  ✅ Fix written (1842 chars)

============================================================
🧪 STEP 5: Running Tests
  ✅ Tests passed!

============================================================
🚀 FINAL STEP: Opening Pull Request
  🎉 Pull Request opened!
  🔗 https://github.com/your-org/repo/pull/43
```

---

## 🧠 How It Works

7 specialized agents, each with one job:

```
[GitHub Issue URL]
        ↓
[Issue Reader]         → Fetches issue title, description, labels
        ↓
[Codebase Explorer]    → Clones repo, identifies relevant files
        ↓
[Bug Localizer]        → Pinpoints exact file + line range
        ↓
[Fix Writer]           → Writes the complete fixed file
        ↓
[Test Runner]          → Runs pytest / npm test
        ↓
    [Router]
   ↙        ↘
Pass       Fail (max 3 attempts)
  ↓           ↓
[PR Opener] [Fix Rewriter] → loops back to Test Runner
```

---

## 🚀 Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
```

Edit `.env`:
```
GROQ_API_KEY=gsk_...   # free key from https://console.groq.com
# GROQ_MODEL=openai/gpt-oss-120b   # optional: override the model without changing code
GITHUB_TOKEN=ghp_...
```

**GitHub Token scopes needed:** `repo` (full access)
Get one at: https://github.com/settings/tokens

### 3. Run
```bash
# Interactive mode
python main.py

# Direct mode
python main.py --issue https://github.com/owner/repo/issues/42
```

### 4. Run the tests
```bash
python -m pytest
```
No API keys needed: the LLM is mocked. The tests cover the patch logic (including
large files), the retry router, the fix nodes and the test-runner sandbox.

---

## 📁 Project Structure

```
autonomous-bug-fixer/
├── main.py                    # Entry point
├── state.py                   # BugFixerState - shared memory
├── graph.py                   # LangGraph graph definition
├── nodes/
│   ├── issue_reader.py        # Fetches GitHub issue
│   ├── codebase_explorer.py   # Clones repo, finds relevant files
│   ├── bug_localizer.py       # Pinpoints the bug location
│   ├── fix_writer.py          # Writes the fix
│   ├── test_runner.py         # Runs the test suite
│   ├── fix_rewriter.py        # Self-correction on test failure
│   └── pr_opener.py           # Creates branch + opens PR
├── tools/
│   ├── github_tools.py        # GitHub API wrapper
│   ├── patch_tools.py         # Applies the LLM's line-range patch to the full file
│   └── sandbox_tools.py       # Runs the repo tests (not container-isolated yet)
├── .env.example
├── tests/                     # pytest suite (LLM mocked)
├── .github/workflows/ci.yml   # runs the tests on every push/PR
└── requirements.txt
```

---

## 🔑 Key LangGraph Concepts Demonstrated

| Concept | Where |
|---|---|
| `StateGraph` with `TypedDict` | `graph.py` + `state.py` |
| 7 specialized nodes | `nodes/` folder |
| Conditional edges (routing) | `graph.py` → `test_result_router()` |
| Self-correction loop | `test_runner` → `fix_rewriter` → `test_runner` |
| Real external tools | GitHub API, subprocess, git |
| Max retry guard | `fix_attempts >= MAX_FIX_ATTEMPTS` |

---

## ⚠️ Limitations

- Tests that were already failing before the fix are recorded first and ignored when judging the fix; a fix counts as passing if nothing new breaks and at least one previously failing test now passes
- Works best on Python repos with pytest
- Large repos (1000+ files) may hit context limits
- Requires write access to the repo to open PRs
- Uses `openai/gpt-oss-120b` via Groq by default (set `GROQ_MODEL` to change it); smaller models struggle with code fixes
- Fixes are applied as line-range patches, so large files are safe, but the bug
  localizer only sees the first ~2000 characters of each candidate file
- Tests run directly on the host (no container isolation yet), so only run it on repos you trust

---

## 🛣️ Roadmap (Phase 2)

- [x] FastAPI backend + React web UI
- [ ] Support for JavaScript/TypeScript repos
- [ ] Webhook trigger (auto-run on new issues)
- [x] Deployed (Render)
- [ ] Slack notification when PR is opened