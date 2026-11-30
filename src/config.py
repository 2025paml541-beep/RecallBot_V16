"""Variant constants and paths. Variant V16 (Table 5 of the MP1 brief)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- Variant V16 -----------------------------------------------------------
VARIANT = "V16"
DOMAIN = "Corporate IT helpdesk"
TWIST = "C"                 # Codes and IDs
WINDOW_K = 6                # turns kept by the `trim` strategy
CONTEXT_WINDOW = 4096       # token limit the budget must respect
DAILY_USERS = 5000          # used in Task 5

# ---- Models (one model for every configuration, so comparisons are fair) ----
CHAT_MODEL = "qwen3.5:9b-mlx"  # served by Ollama; qwen3:4b ignored think=False and leaked reasoning into replies
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # 384-d, mean pooling
TOKENIZER = "cl100k_base"   # tiktoken encoding used for every token count

# ---- Retrieval ---------------------------------------------------------------
CHUNK_SIZES = (128, 256)    # tokens; KB docs are ~350-450 tokens, so 512 would embed whole docs
CHUNK_OVERLAP = 0.15        # 15% of chunk size, inside the required 10-20%
RRF_K = 60
BM25_K1 = 1.2
BM25_B = 0.75

# ---- Paths -------------------------------------------------------------------
KB_DIR = ROOT / "data" / "kb"
DB_DIR = ROOT / "db"
INDEX_DIR = ROOT / "index"
MEMORY_DIR = ROOT / "memory"
LOG_FILE = ROOT / "logs" / "calls.jsonl"
RESULTS_DIR = ROOT / "results"
SKILLS_DIR = ROOT / "skills"

VALID_CONFIGS = {"full", "trim", "summary", "no_rag", "hybrid", "hybrid_sem", "hybrid_mem"}
VALID_CALL_TYPES = {"nlu", "chat", "summary", "extract", "importance", "reflect", "label",
                    "embed", "tool", "judge"}
