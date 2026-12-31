import hashlib
import json
from typing import Optional, Type

from openai import InternalServerError, OpenAI, RateLimitError
from pydantic import BaseModel

from pipeline.config import API_KEY, BASE_URL, CACHE_DIR, FALLBACK_MODELS
from pipeline.storage import atomic_write_json, read_json

client = OpenAI(api_key=API_KEY, base_url=BASE_URL, timeout=30.0)


def make_hash(system_prompt: str, user_payload: str) -> str:
    raw = f"{system_prompt}||{user_payload}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def call_llm_deterministic(
        system_prompt: str,
        user_payload: str,
        use_cache: bool = True,
        schema: Optional[Type[BaseModel]] = None,
) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"{make_hash(system_prompt, user_payload)}.json"

    if use_cache and cache_file.exists():
        print(f"  [CACHE HIT] Returning saved output ({cache_file.name})")
        data = read_json(cache_file, {})
        return schema.model_validate(data).model_dump() if schema else data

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
            raw_data = json.loads(response.choices[0].message.content)
            validated = schema.model_validate(raw_data).model_dump() if schema else raw_data
            if use_cache:
                atomic_write_json(cache_file, validated)
            print(f"  [OK] Responded via {model_name}")
            return validated
        except (RateLimitError, InternalServerError) as err:
            last_error = err
            status = getattr(err, "status_code", "error")
            if idx < len(FALLBACK_MODELS) - 1:
                print(f"  [FALLBACK] {model_name} hit {status} → switching to {FALLBACK_MODELS[idx + 1]}")
            else:
                print(f"  [FAILED] {model_name} hit {status} — no fallback models left.")

    raise last_error