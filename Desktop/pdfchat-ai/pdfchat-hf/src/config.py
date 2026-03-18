import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

LLM_MODEL       = "llama-3.3-70b-versatile"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

PDF_STRATEGY          = "fast"   # we can change to these: "auto" | "hi_res" | "fast"
CHUNK_MAX_CHARACTERS  = 1000
CHUNK_NEW_AFTER_CHARS = 800

CHROMA_DB_DIR = "data/chroma_db"

MAX_TOKENS      = 2000
TEMPERATURE     = 0.3
RETRIEVAL_TOP_K = 3
MAX_RETRIES     = 3
RATE_LIMIT_WAIT = 60