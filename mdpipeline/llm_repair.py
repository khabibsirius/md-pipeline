# llm_repair.py
import logging
import re
from openai import OpenAI
from config import MODEL, OLLAMA_URL, USE_LLM_THRESHOLD, ENABLE_LLM

client = OpenAI(base_url=OLLAMA_URL, api_key="ollama", timeout=45)

def needs_llm(text):
    """Determine if chunk really needs LLM processing."""
    if not ENABLE_LLM:
        return False
    if len(text) < USE_LLM_THRESHOLD:
        return False
    # Check for table-like structures with obvious misalignment
    if '|' in text and not re.search(r'\|[\s-]+\|', text):  # missing alignment row
        return True
    # Check for very high symbol density (possible formula garbage)
    symbols = sum(1 for c in text if not c.isalpha() and not c.isspace())
    if len(text) > 0 and symbols / len(text) > 0.4:
        return True
    # Check for mixed scripts in a way that suggests corruption
    if re.search(r'[a-z][а-я]|[а-я][a-z]', text, re.I):
        return True
    return False

def repair_with_llm(text):
    """Use LLM only for targeted repair with a strict no‑hallucination prompt."""
    if not ENABLE_LLM:
        return text
    if len(text) > 4000:
        text = text[:4000] + "… [truncated]"
    try:
        prompt = f"""Fix only formatting errors in the following OCR text. 
Do not add, remove, or change any words. Do not summarize. 
Output only the corrected text, nothing else.

Text:
{text}"""
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a precise OCR fixer. You never add content."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            max_tokens=min(2000, len(text)*2)
        )
        return response.choices[0].message.content
    except Exception as e:
        logging.error(f"LLM error: {e}")
        return text