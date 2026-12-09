import os
import json
import yaml
import time
from google import genai
from groq import Groq

def run_config(config_name, model, task_id, prompt, max_retries=3):
    """Runs a specific configuration with retry logic for API rate limits."""
    print(f"Running Config {config_name} ({model}) on task {task_id}...")
    
    status = "error"
    tokens = {"input": 0, "output": 0, "cached": 0}
    latency = 0.0

    for attempt in range(max_retries):
        try:
            start_time = time.time()
            if "gemini" in model:
                client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
                response = client.models.generate_content(model=model, contents=prompt)
                usage = response.usage_metadata
                tokens = {
                    "input": usage.prompt_token_count,
                    "output": usage.candidates_token_count,
                    "cached": getattr(usage, "cached_content_token_count", 0) or 0
                }
            else:
                client = Groq(api_key=os.environ["GROQ_API_KEY"])
                response = client.chat.completions.create(
                    model=model, messages=[{"role": "user", "content": prompt}], max_tokens=100
                )
                usage = response.usage
                tokens = {
                    "input": usage.prompt_tokens,
                    "output": usage.completion_tokens,
                    "cached": 0
                }
            
            latency = time.time() - start_time
            status = "success"
            break # Break out of retry loop if successful
            
        except Exception as e:
            print(f"  ⚠️ Attempt {attempt + 1} failed: {str(e)[:80]}...")
            if attempt == max_retries - 1:
                print(f"  ❌ {config_name} failed permanently.")
            else:
                time.sleep(3) # Wait 3 seconds before retrying

    # Save the run file
    os.makedirs(f"runs/{task_id}", exist_ok=True)
    run_file = f"runs/{task_id}/{config_name}.json"
    
    run_data = {
        "task_id": task_id,
        "config": config_name,
        "model": model,
        "status": status,
        "tokens": tokens,
        "latency_seconds": round(latency, 2),
        "timestamp": time.time()
    }
    
    with open(run_file, "w") as f:
        json.dump(run_data, f, indent=2)
    
    if status == "success":
        print(f"  ✅ Saved {run_file}")
    else:
        print(f"  ⚠️ Saved {run_file} with error status")

def main():
    configs = {
        "A": "gemini-3.8-flash",        # Strongest
        "B": "openai/gpt-oss-20b",      # Cheapest
        "Best": "gemini-3.5-flash-lite" # Our plugin's choice
    }

    tasks = [
        {"id": "swe-001", "prompt": "Write a Python function to add two numbers."},
        {"id": "swe-002", "prompt": "Write a Python function to reverse a string."},
        {"id": "swe-003", "prompt": "Write a Python function to check if a number is even."}
    ]

    for task in tasks:
        for config_name, model in configs.items():
            run_config(config_name, model, task["id"], task["prompt"])
            time.sleep(1) # Small delay between calls to avoid hitting rate limits

if __name__ == "__main__":
    main()
