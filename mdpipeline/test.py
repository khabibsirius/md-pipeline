from openai import OpenAI
from config import OLLAMA_URL, MODEL
import time


def test_ollama():
    print(f"Testing connection to Ollama at {OLLAMA_URL}")
    print(f"Using model: {MODEL}")

    client = OpenAI(
        base_url=OLLAMA_URL,
        api_key="ollama",
        timeout=10
    )

    try:
        # Test 1: List models
        print("\n1. Checking if Ollama is running...")
        start = time.time()
        models = client.models.list()
        print(f"✅ Connected! Took {time.time() - start:.2f}s")
        print(f"Available models: {[m.id for m in models.data]}")

        # Test 2: Simple completion
        print("\n2. Testing simple completion...")
        start = time.time()
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": "Say 'OK'"}],
            max_tokens=5
        )
        print(f"✅ Got response: {response.choices[0].message.content}")
        print(f"Took {time.time() - start:.2f}s")

        print("\n✅ Ollama is working correctly!")
        return True

    except Exception as e:
        print(f"\n❌ Error connecting to Ollama: {e}")
        print("\nTroubleshooting steps:")
        print("1. Is Ollama running? Run: ollama serve")
        print("2. Is the model pulled? Run: ollama pull {MODEL}")
        print("3. Check if URL is correct:", OLLAMA_URL)
        return False


if __name__ == "__main__":
    test_ollama()