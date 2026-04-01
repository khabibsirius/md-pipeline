# pipeline.py
import os
import re
import logging
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import INPUT_FOLDER, OUTPUT_FOLDER, PARALLEL_WORKERS
from ocr_cleaner import clean_uzbek_ocr
from chunker import split_markdown
from llm_repair import needs_llm, repair_with_llm

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename=f"logs/pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def process_file(filepath):
    filename = os.path.basename(filepath)
    print(f"\n📄 Processing: {filename}")
    start = time.time()

    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    print(f"   Original: {len(text):,} chars")

    # Stage 1: Rule‑based cleaning
    print("   🔧 Stage 1: Rule‑based cleaning...")
    text = clean_uzbek_ocr(text)

    # Stage 2: Chunk and optionally use LLM
    print("   ✂️  Stage 2: Chunking and selective LLM repair...")
    chunks = split_markdown(text)
    print(f"   📦 Created {len(chunks)} chunks")

    results = [None] * len(chunks)
    llm_used = 0

    with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
        future_to_idx = {}
        for idx, chunk in enumerate(chunks):
            if needs_llm(chunk.text):
                future = executor.submit(repair_with_llm, chunk.text)
                future_to_idx[future] = idx
            else:
                results[idx] = chunk.text

        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            try:
                results[idx] = future.result(timeout=60)
                llm_used += 1
            except Exception as e:
                logging.error(f"Chunk {idx} failed: {e}")
                results[idx] = chunks[idx].text
            done = sum(1 for r in results if r is not None)
            print(f"   Progress: {done}/{len(chunks)} chunks (LLM: {llm_used})", end='\r')

    final_text = "\n\n".join(results)
    final_text = re.sub(r'\n{3,}', '\n\n', final_text)

    elapsed = time.time() - start
    print(f"\n   ✅ Completed in {elapsed:.1f}s (LLM used on {llm_used}/{len(chunks)} chunks)")
    return final_text

def main():
    print("🚀 Uzbek OCR Markdown Pipeline (Improved)")
    print("=" * 50)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    files = [f for f in os.listdir(INPUT_FOLDER) if f.endswith('.md')]
    print(f"Found {len(files)} files\n")

    for i, filename in enumerate(files, 1):
        print(f"[{i}/{len(files)}] ", end="")
        input_path = os.path.join(INPUT_FOLDER, filename)
        output_path = os.path.join(OUTPUT_FOLDER, filename)

        try:
            result = process_file(input_path)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"   💾 Saved to {output_path}")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            logging.error(f"Fatal error in {filename}", exc_info=True)

    print("\n" + "=" * 50)
    print("✅ Pipeline finished!")

if __name__ == "__main__":
    main()