
### Claim 5: The router integrates successfully with live Gemini and Groq free-tier APIs.
- **Confidence:** 5/5 (Proven)
- **Evidence:** `scripts/live_api_test.py` and `runs/live-api-test/output.json`. 
- **Scope:** We successfully made live calls to `gemini-3.5-flash-lite` and `openai/gpt-oss-20b`, verifying token reporting and reading the `cached_tokens` field. (Note: Cached tokens were 0 because the prompts were new and tiny; live cache hits require larger prompts or repeated calls within the cache window).
