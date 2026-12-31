import os
import re
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
FEATURES_DIR = BASE_DIR / "features"
MEMORY_DIR = BASE_DIR / "memory"
MEMORY_FILE = MEMORY_DIR / "product_knowledge.json"
SKILLS_DIR = BASE_DIR / "skills"
CACHE_DIR = BASE_DIR / "cache"

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
PRIMARY_MODEL = os.getenv("MODEL_NAME") or "gemini-3.5-flash-lite"

FALLBACK_MODELS = list(dict.fromkeys([
    PRIMARY_MODEL,
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]))

VALID_CATEGORIES = [
    "Positive",
    "Negative",
    "Boundary",
    "State-Transition",
    "Integration",
    "E2E",
    "Regression",
    "Security",
    "Accessibility",
    "Performance",
    "Observability",
    "Data Integrity",
    "Compatibility",
]

CSV_COLUMNS = [
    "id",
    "scenario_id",
    "category",
    "priority",
    "traceability",
    "title",
    "preconditions",
    "test_data",
    "steps",
    "expected_result",
]

FEATURE_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def validate_feature_name(name: str) -> str:
    """Block path traversal (../), spaces, and unsafe characters."""
    cleaned = name.strip().lower()
    if not FEATURE_NAME_PATTERN.match(cleaned):
        raise ValueError(
            "Invalid feature name. Use 2-64 lowercase letters, numbers, '-' or '_' only."
        )
    target = (FEATURES_DIR / cleaned).resolve()
    if FEATURES_DIR.resolve() not in target.parents:
        raise ValueError("Unsafe feature path detected.")
    return cleaned


def get_feature_dir(name: str) -> Path:
    return FEATURES_DIR / validate_feature_name(name)