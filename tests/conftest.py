import os

# The nodes build a ChatGroq client at import time, which refuses to start
# without a key. Tests never call the real API (the LLM is always mocked).
os.environ.setdefault("GROQ_API_KEY", "test-key")
