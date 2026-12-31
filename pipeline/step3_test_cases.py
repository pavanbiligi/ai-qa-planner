import csv
import json
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import InternalServerError, OpenAI, RateLimitError

# Always anchor paths to the project root (works from any folder!)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL_NAME = os.getenv("MODEL_NAME")

SYSTEM_PROMPT = """
You are a Senior QA Engineer expanding APPROVED high-level test scenarios into
detailed, execution-ready manual test cases.

STRICT RULES:
1. Generate test cases ONLY for the approved scenarios provided. Do NOT invent
   new unapproved features or scenarios.
2. Cover EVERY approved scenario ID at least once.
3. Rely strictly on the spec and confirmed QA answers. If an exact message or
   value wasn't given, write a verifiable check (e.g., "Inline validation error is displayed")
   rather than inventing fake copy.
4. Never write vague expected results like "works correctly" or "behaves as expected".
5. Number steps clearly (1. ..., 2. ..., 3. ...).

Return ONLY valid JSON in this exact format:
{
  "test_cases": [
    {
      "id": "TC-001",
      "scenario_id": "SC-01",
      "category": "Positive",
      "priority": "High",
      "traceability": "REQ-1 / Q1",
      "title": "Clear test case title",
      "preconditions": "Required setup/state before starting",
      "test_data": "Specific input values (e.g., SAVE123456)",
      "steps": "1. Open checkout page\\n2. Enter code\\n3. Click Apply",
      "expected_result": "Specific, verifiable outcome"
    }
  ]
}
"""

VAGUE_PHRASES = ["works correctly", "works properly", "as expected", "behaves correctly"]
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


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def save_csv(path: Path, test_cases: list) -> None:
    # utf-8-sig ensures Excel opens special characters cleanly
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for tc in test_cases:
            writer.writerow({col: tc.get(col, "") for col in CSV_COLUMNS})


def run_step_3(spec_text: str, answers: dict, approved_scenarios: dict) -> dict:
    user_payload = json.dumps(
        {
            "feature_spec": spec_text,
            "qa_answers": answers,
            "approved_scenarios": approved_scenarios.get("scenarios", []),
        },
        indent=2,
    )

    for attempt in range(1, 4):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_payload},
                ],
            )
            return json.loads(response.choices[0].message.content)
        except (InternalServerError, RateLimitError) as err:
            if attempt == 3:
                raise
            wait_sec = 5 * attempt
            print(f"Server busy ({err.status_code}). Retrying in {wait_sec}s...")
            time.sleep(wait_sec)


def run_quality_check(approved_scenarios: list, test_cases: list) -> None:
    approved_ids = {sc["id"] for sc in approved_scenarios}
    covered_ids = {tc.get("scenario_id") for tc in test_cases}
    missing_ids = sorted(approved_ids - covered_ids)

    vague_found = []
    seen_titles = set()
    duplicates = []

    for tc in test_cases:
        exp = str(tc.get("expected_result", "")).lower()
        if any(phrase in exp for phrase in VAGUE_PHRASES):
            vague_found.append(tc.get("id"))

        title_key = str(tc.get("title", "")).strip().lower()
        if title_key in seen_titles:
            duplicates.append(tc.get("id"))
        seen_titles.add(title_key)

    print("\n--- Automated Quality Check ---")
    print(f"• Scenarios covered: {len(approved_ids & covered_ids)} / {len(approved_ids)}")
    if missing_ids:
        print(f"⚠ Missing scenario(s): {', '.join(missing_ids)}")
    if vague_found:
        print(f"⚠ Vague expected result(s): {', '.join(vague_found)}")
    if duplicates:
        print(f"⚠ Duplicate title(s): {', '.join(duplicates)}")
    if not (missing_ids or vague_found or duplicates):
        print("All quality checks passed!")


if __name__ == "__main__":
    feature_name = input("Enter feature folder name (default: apply_coupon): ").strip() or "apply_coupon"
    feature_dir = BASE_DIR / "features" / feature_name

    spec_path = feature_dir / "spec.md"
    a_path = feature_dir / "01_answers.json"
    sc_path = feature_dir / "02_scenarios_approved.json"

    for p in (spec_path, a_path, sc_path):
        if not p.exists():
            print(f"Missing required file: {p}. Complete Steps 1 & 2 first.")
            raise SystemExit(1)

    spec_text = spec_path.read_text(encoding="utf-8")
    answers = load_json(a_path)
    approved_scenarios = load_json(sc_path)

    print(f"\nExpanding {len(approved_scenarios.get('scenarios', []))} approved scenarios into test cases...")
    result = run_step_3(spec_text, answers, approved_scenarios)
    test_cases = result.get("test_cases", [])

    json_path = feature_dir / "03_test_cases.json"
    csv_path = feature_dir / "03_test_cases.csv"
    save_json(json_path, result)
    save_csv(csv_path, test_cases)

    print(f"\nGenerated {len(test_cases)} test case(s)!")
    print(f"• JSON saved → {json_path}")
    print(f"• CSV saved  → {csv_path}")

    run_quality_check(approved_scenarios.get("scenarios", []), test_cases)