import hashlib
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import InternalServerError, OpenAI, RateLimitError

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / "cache"
load_dotenv(BASE_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
    timeout=30.0,  # Never let a hung server freeze the UI forever
)

PRIMARY_MODEL = os.getenv("MODEL_NAME") or "gemini-3.5-flash-lite"

# Build deduplicated fallback list: .env model first, then other free-tier models
FALLBACK_MODELS = list(dict.fromkeys([
    PRIMARY_MODEL,
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]))


def make_hash(system_prompt: str, user_payload: str) -> str:
    """Fingerprint only prompts + inputs so cache hits stay valid across fallbacks."""
    raw = f"{system_prompt}||{user_payload}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def call_llm_deterministic(system_prompt: str, user_payload: str, use_cache: bool = True) -> dict:
    """Calls the LLM with temperature=0 and immediately switches models on 429/500/503."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_key = make_hash(system_prompt, user_payload)
    cache_file = CACHE_DIR / f"{cache_key}.json"

    if use_cache and cache_file.exists():
        print(f"  [CACHE HIT] Returning exact saved output ({cache_file.name})")
        return json.loads(cache_file.read_text(encoding="utf-8"))

    last_error = None
    for idx, model_name in enumerate(FALLBACK_MODELS):
        try:
            print(f"  [MODEL] Calling {model_name}...")
            response = client.chat.completions.create(
                model=model_name,
                temperature=0.0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
            )
            data = json.loads(response.choices[0].message.content)
            if use_cache:
                cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(f"  [OK] Responded via {model_name}")
            return data
        except (RateLimitError, InternalServerError) as err:
            last_error = err
            status = getattr(err, "status_code", "error")
            if idx < len(FALLBACK_MODELS) - 1:
                next_model = FALLBACK_MODELS[idx + 1]
                print(f"  [FALLBACK] {model_name} hit {status} → switching immediately to {next_model}")
            else:
                print(f"  [FAILED] {model_name} hit {status} — no fallback models left.")

    raise last_error