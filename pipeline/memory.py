from datetime import date
from pathlib import Path
from typing import Tuple

from pipeline.config import MEMORY_FILE
from pipeline.storage import atomic_write_json, read_json


def _normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def load_memory(path: Path = MEMORY_FILE) -> dict:
    data = read_json(path, {"product_rules": []})
    # Upgrade legacy rules in place without breaking old files
    rules = data.get("product_rules", [])
    for idx, r in enumerate(rules, start=1):
        r.setdefault("id", f"RULE-{idx:03d}")
        r.setdefault("source_feature", r.get("feature", "unknown"))
        r.setdefault("scope", "product")
        r.setdefault("status", "active")
    return {"product_rules": rules}


def get_active_rules(scope: str = None, path: Path = MEMORY_FILE) -> list:
    rules = load_memory(path)["product_rules"]
    active = [r for r in rules if r.get("status") == "active"]
    if scope:
        active = [r for r in active if r.get("scope") in ("product", scope)]
    return active


def add_rule(
        source_feature: str,
        category: str,
        question: str,
        rule_text: str,
        scope: str = "product",
        path: Path = MEMORY_FILE,
) -> Tuple[bool, dict]:
    """Add a rule with duplicate detection. Returns (added?, rule_or_existing)."""
    data = load_memory(path)
    rules = data["product_rules"]

    norm_q = _normalize(question)
    norm_r = _normalize(rule_text)
    for existing in rules:
        if (
                existing.get("status") == "active"
                and _normalize(existing.get("question", "")) == norm_q
                and _normalize(existing.get("rule", "")) == norm_r
        ):
            return False, existing

    next_id = f"RULE-{len(rules) + 1:03d}"
    new_rule = {
        "id": next_id,
        "source_feature": source_feature,
        "scope": scope,
        "status": "active",
        "category": category,
        "question": question.strip(),
        "rule": rule_text.strip(),
        "confirmed_on": date.today().isoformat(),
    }
    rules.append(new_rule)
    atomic_write_json(path, data, keep_history=True)
    return True, new_rule