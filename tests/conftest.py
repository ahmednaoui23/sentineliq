"""Les tests tournent hors ligne : LLM factice, tracing désactivé."""

import os

os.environ["SENTINELIQ_LLM_PROVIDER"] = "mock"
os.environ["GROQ_API_KEY"] = ""
os.environ["LANGFUSE_PUBLIC_KEY"] = ""
os.environ["LANGFUSE_SECRET_KEY"] = ""
