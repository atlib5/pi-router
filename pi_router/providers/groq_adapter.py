import os
from groq import Groq

def call(prompt: str, model: str = "llama-3.1-8b-instant") -> dict:
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1024,
    )
    usage = response.usage
    cached = 0
    details = getattr(usage, "prompt_tokens_details", None)
    if details is not None:
        cached = getattr(details, "cached_tokens", 0) or 0
    return {
        "MOCK": False,
        "text": response.choices[0].message.content,
        "input_tokens": usage.prompt_tokens,
        "cached_tokens": cached,
        "uncached_tokens": max(usage.prompt_tokens - cached, 0),
        "output_tokens": usage.completion_tokens,
    }