# config.py
import os
from dotenv import load_dotenv

load_dotenv()

# API settings (keep for fallback or small fixes)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Ollama settings
MODEL = "llama3:8b"  # or a smaller, more reliable model
OLLAMA_URL = "http://localhost:11434/v1"

# Folders
INPUT_FOLDER = "raw_files"
OUTPUT_FOLDER = "final_output"

# Processing settings
MAX_CHUNK = 3000
PARALLEL_WORKERS = 2
USE_LLM_THRESHOLD = 1000  # Only use LLM for chunks this size or larger
ENABLE_LLM = True         # Set to False to disable LLM completely

# Noise patterns (keep as is)
NOISE_PATTERNS = [
    r"ISBN\s+[0-9\-xX]+",
    r"UO['‘]?[KК]:?\s+\d+.*",
    r"KBK\s+\d+.*",
    r"TOSHKENT\s*-\s*20\d{2}",
    r"©.*?\d{4}",
]

# Character replacements
CHAR_REPLACEMENTS = {
    "o'": "o‘",
    "g'": "g‘",
    "’": "‘",
    "`": "‘",
    '"': "\"",
    "''": "\"",
}