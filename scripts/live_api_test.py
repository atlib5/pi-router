import os
import json
from google import genai
from groq import Groq

def test_live_apis():
    print("Testing live Gemini and Groq API connections...\n")
    
    # 1. Test Gemini (Updated to 3.5-flash-lite)
    try:
        gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        response = gemini_client.models.generate_content(
            model="gemini-3.5-flash-lite", 
            contents="Say 'Hello from Gemini' in exactly 4 words."
        )
        usage = response.usage_metadata
        cached = getattr(usage, "cached_content_token_count", 0) or 0
        print(f"✅ Gemini Success: {response.text.strip()}")
        print(f"   - Input Tokens: {usage.prompt_token_count}")
        print(f"   - Cached Tokens: {cached}")
        print(f"   - Output Tokens: {usage.candidates_token_count}")
    except Exception as e:
        print(f"❌ Gemini Failed: {e}")

    print("\n------------------------\n")

    # 2. Test Groq (Updated to gpt-oss-20b which supports caching)
    try:
        groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "user", "content": "Say 'Hello from Groq' in exactly 4 words."}],
            max_tokens=20
        )
        usage = response.usage
        details = getattr(usage, "prompt_tokens_details", None)
        cached = getattr(details, "cached_tokens", 0) if details else 0
        print(f"✅ Groq Success: {response.choices[0].message.content.strip()}")
        print(f"   - Input Tokens: {usage.prompt_tokens}")
        print(f"   - Cached Tokens: {cached}")
        print(f"   - Output Tokens: {usage.completion_tokens}")
    except Exception as e:
        print(f"❌ Groq Failed: {e}")

if __name__ == "__main__":
    test_live_apis()
