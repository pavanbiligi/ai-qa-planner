import json
import os
import time
from datetime import date
from pathlib import Path
from dotenv import load_dotenv
from openai import InternalServerError, OpenAI, RateLimitError

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL_NAME = os.getenv("MODEL_NAME")
SKILLS_DIR = Path("skills")

SYSTEM_PROMPT = """
You are a Senior QA Engineer creating a high-level Test Scenario Matrix
BEFORE writing detailed test cases.

RULES:
1. Rely ONLY on the explicit facts, spec, and the QA's confirmed answers.
   DO NOT invent business rules, error text, or unstated features.
2. If any answer is blank, vague, or says "not applicable", do NOT assume —
   list it in "unresolved_notes" (or exclude inapplicable tests).
3. Decide which test categories apply and justify each choice:
   Positive, Negative, Boundary, State-Transition, Integration, E2E, Regression, Security.
4. Use the provided QA Skills checklists to ensure deep coverage wherever relevant.
5. Write concise ONE-LINE scenarios (do NOT write full test steps yet).

Return ONLY valid JSON in this exact format:
{
  "selected_categories": [
    {"category": "Positive", "reason": "Why it applies to this feature"}
  ],
  "unresolved_notes": ["Any blank/unclear item flagged instead of assumed"],
  "scenarios": [
    {
      "id": "SC-01",
      "category": "Positive | Negative | Boundary | State-Transition | Integration | E2E | Regression | Security",
      "priority": "High | Medium | Low",
      "traceability": "REQ-1 / Q1",
      "title": "Concise one-line scenario description"
    }
  ]
}
"""


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_skills() -> dict:
    skills = {}
    if SKILLS_DIR.exists():
        for skill_file in sorted(SKILLS_DIR.glob("*.md")):
            skills[skill_file.stem] = skill_file.read_text(encoding="utf-8")
    return skills


def run_step_2(spec_text: str, gate1_data: dict, answers: dict, skills: dict) -> dict:
    user_payload = json.dumps(
        {
            "feature_spec": spec_text,
            "explicit_facts": gate1_data.get("explicit_facts", []),
            "suspected_dependencies": gate1_data.get("suspected_dependencies", []),
            "qa_answers": answers,
            "qa_skills": skills,
        },
        indent=2,
    )

    # Auto-retry up to 3 times if the server returns 503 or 429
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


def append_scenarios_to_spec(spec_path: Path, approved_data: dict) -> None:
    lines = [f"\n\n## Approved Scenarios (Gate 2 - {date.today().isoformat()})"]
    for sc in approved_data.get("scenarios", []):
        lines.append(
            f"- **{sc['id']}** [{sc['category']} | {sc['priority']} | {sc['traceability']}] {sc['title']}"
        )
    with open(spec_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    feature_name = input("Enter feature folder name (default: apply_coupon): ").strip() or "apply_coupon"
    feature_dir = Path("features") / feature_name

    spec_path = feature_dir / "spec.md"
    q_path = feature_dir / "01_questions.json"
    a_path = feature_dir / "01_answers.json"

    for p in (spec_path, q_path, a_path):
        if not p.exists():
            print(f"Missing required file: {p}. Run step1_questions.py first.")
            raise SystemExit(1)

    spec_text = spec_path.read_text(encoding="utf-8")
    gate1_data = load_json(q_path)
    answers = load_json(a_path)
    skills = load_skills()

    print(f"\nLoaded {len(skills)} QA skill(s): {', '.join(skills.keys())}")
    print(f"Generating test strategy & high-level scenarios for '{feature_name}'...")

    result = run_step_2(spec_text, gate1_data, answers, skills)
    draft_path = feature_dir / "02_scenarios.json"
    save_json(draft_path, result)

    print("\n--- Selected Test Categories ---")
    for item in result["selected_categories"]:
        print(f"• {item['category']}: {item['reason']}")

    if result.get("unresolved_notes"):
        print("\n--- Unresolved Notes (Not Assumed!) ---")
        for note in result["unresolved_notes"]:
            print(f"⚠ {note}")

    print(f"\n--- Draft Scenarios ({len(result['scenarios'])}) ---")
    for sc in result["scenarios"]:
        print(f"[{sc['id']}] ({sc['category']} | {sc['priority']} | {sc['traceability']}) {sc['title']}")

    print(f"\nDraft saved → {draft_path}")
    print("You can edit 02_scenarios.json right now to add/remove scenarios before approving.")
    choice = input("\nType 'approve' to lock scenarios and update spec.md: ").strip().lower()

    if choice == "approve":
        approved_data = load_json(draft_path)
        approved_path = feature_dir / "02_scenarios_approved.json"
        save_json(approved_path, approved_data)
        append_scenarios_to_spec(spec_path, approved_data)
        print(f"\nApproved! Saved → {approved_path}")
        print(f"spec.md updated → {spec_path}")
        print("Ready for Step 3 (Full Test Cases → CSV)!")
    else:
        print("\nNot approved yet. Edit 02_scenarios.json if needed, then re-run when ready.")