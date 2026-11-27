"""
LLM configuration
-----------------
One place that decides which model every node uses.

Change the model WITHOUT touching code by setting GROQ_MODEL in .env (or in the
Render environment settings), e.g.  GROQ_MODEL=openai/gpt-oss-120b

History: the project originally hard-coded `llama-3.3-70b-versatile` in four
files. Groq retired that model on 16 Aug 2026, which made every run fail with a
404 `model_not_found` error. Keeping the name in one setting means the next
retirement is a one-line change instead of a code change.
"""

import os

from langchain_groq import ChatGroq

# Groq's recommended replacement for llama-3.3-70b-versatile
# (https://console.groq.com/docs/deprecations).
DEFAULT_MODEL = "openai/gpt-oss-120b"


def get_model_name() -> str:
    return os.getenv("GROQ_MODEL") or DEFAULT_MODEL


def get_llm() -> ChatGroq:
    return ChatGroq(model=get_model_name(), temperature=0)
