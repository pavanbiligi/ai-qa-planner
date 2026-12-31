import hashlib
import json
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import InternalServerError, OpenAI, RateLimitError

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache"
load_dotenv(BASE_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL_NAME = os.getenv("MODEL_NAME")


def make_hash(system_prompt: str, user_payload: str) -> str:
    """Create a unique fingerprint for the model + prompts + inputs."""
    raw = f"{MODEL_NAME}||{system_prompt}||{user_payload}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def call_llm_deterministic(system_prompt: str, user_payload: str, use_cache: bool = True) -> dict:
    """Calls the LLM with temperature=0 and returns cached output if inputs didn't change."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = make_hash(system_prompt, user_payload)
    cache_file = CACHE_DIR / f"{cache_key}.json"

    if use_cache and cache_file.exists():
        print(f"  [CACHE HIT] Returning exact saved output ({cache_file.name})")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    for attempt in range(1, 4):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                temperature=0.0,   # Strictest consistency setting
                #seed=42,           # Best-effort fixed seed
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
            )
            data = json.loads(response.choices[0].message.content)
            if use_cache:
                cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
            return data
        except (InternalServerError, RateLimitError) as err:
            if attempt == 3:
                raise
            wait_sec = 5 * attempt
            print(f"  Server busy ({err.status_code}). Retrying in {wait_sec}s...")
            time.sleep(wait_sec)