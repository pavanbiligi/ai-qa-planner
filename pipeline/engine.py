import csv
import io
import json
from datetime import date
from pathlib import Path

from pipeline.config import CSV_COLUMNS, SKILLS_DIR, get_feature_dir
from pipeline.llm_cache import call_llm_deterministic
from pipeline.memory import get_active_rules
from pipeline.prompts import PROMPT_STEP_1, PROMPT_STEP_2, PROMPT_STEP_3
from pipeline.schemas import Gate1Output, Gate2Output, Step3Output
from pipeline.storage import atomic_write_json, atomic_write_text, read_json


def load_skills() -> dict:
    if not SKILLS_DIR.exists():
        return {}
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted(SKILLS_DIR.glob("*.md"))}


def run_gate_1(feature_name: str, use_cache: bool = True) -> dict:
    feature_dir = get_feature_dir(feature_name)
    spec_text = (feature_dir / "spec.md").read_text(encoding="utf-8")
    payload = json.dumps(
        {"feature_spec": spec_text, "known_product_rules": get_active_rules(scope=feature_name)},
        indent=2,
    )
    result = call_llm_deterministic(PROMPT_STEP_1, payload, use_cache=use_cache, schema=Gate1Output)
    atomic_write_json(feature_dir / "01_questions.json", result, keep_history=True)
    return result


def run_gate_2(feature_name: str, use_cache: bool = True) -> dict:
    feature_dir = get_feature_dir(feature_name)
    gate1 = read_json(feature_dir / "01_questions.json", {})
    payload = json.dumps(
        {
            "feature_spec": (feature_dir / "spec.md").read_text(encoding="utf-8"),
            "explicit_facts": gate1.get("explicit_facts", []),
            "suspected_dependencies": gate1.get("suspected_dependencies", []),
            "qa_answers": read_json(feature_dir / "01_answers.json", {}),
            "qa_skills": load_skills(),
        },
        indent=2,
    )
    result = call_llm_deterministic(PROMPT_STEP_2, payload, use_cache=use_cache, schema=Gate2Output)
    atomic_write_json(feature_dir / "02_scenarios.json", result, keep_history=True)
    return result


def run_step_3(feature_name: str, use_cache: bool = True) -> dict:
    feature_dir = get_feature_dir(feature_name)
    approved = read_json(feature_dir / "02_scenarios_approved.json", {})
    payload = json.dumps(
        {
            "feature_spec": (feature_dir / "spec.md").read_text(encoding="utf-8"),
            "qa_answers": read_json(feature_dir / "01_answers.json", {}),
            "approved_scenarios": approved.get("scenarios", []),
        },
        indent=2,
    )
    result = call_llm_deterministic(PROMPT_STEP_3, payload, use_cache=use_cache, schema=Step3Output)
    atomic_write_json(feature_dir / "03_test_cases.json", result, keep_history=True)
    csv_bytes = test_cases_to_csv_bytes(result.get("test_cases", []))
    (feature_dir / "03_test_cases.csv").write_bytes(csv_bytes)
    return result


def test_cases_to_csv_bytes(test_cases: list) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for tc in test_cases:
        writer.writerow({col: tc.get(col, "") for col in CSV_COLUMNS})
    return buf.getvalue().encode("utf-8-sig")


def append_answers_to_spec(spec_path: Path, answers: dict) -> None:
    current = spec_path.read_text(encoding="utf-8") if spec_path.exists() else ""
    lines = [f"\n\n## Clarified Rules (Gate 1 - {date.today().isoformat()})"]
    for qid, item in answers.items():
        if item.get("answer"):
            lines.append(f"- **{qid} ({item.get('category', '')}):** {item.get('question', '')}")
            lines.append(f"  - **Confirmed:** {item['answer']}")
    atomic_write_text(spec_path, current + "\n".join(lines) + "\n", keep_history=True)


def append_scenarios_to_spec(spec_path: Path, scenarios: list) -> None:
    current = spec_path.read_text(encoding="utf-8") if spec_path.exists() else ""
    lines = [f"\n\n## Approved Scenarios (Gate 2 - {date.today().isoformat()})"]
    for sc in scenarios:
        lines.append(
            f"- **{sc.get('id','')}** [{sc.get('category','')} | {sc.get('priority','')} | {sc.get('traceability','')}] {sc.get('title','')}"
        )
    atomic_write_text(spec_path, current + "\n".join(lines) + "\n", keep_history=True)