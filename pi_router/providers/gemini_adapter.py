import os
from google import genai

def call(prompt: str, model: str = "gemini-2.5-flash") -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(model=model, contents=prompt)
    usage = response.usage_metadata
    cached = getattr(usage, "cached_content_token_count", 0) or 0
    return {
        "MOCK": False,
        "text": response.text,
        "input_tokens": usage.prompt_token_count,
        "cached_tokens": cached,
        "uncached_tokens": max(usage.prompt_token_count - cached, 0),
        "output_tokens": usage.candidates_token_count,
    }