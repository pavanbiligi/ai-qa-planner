import json
import os
from datetime import date
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# 1. Load settings from .env
load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL_NAME = os.getenv("MODEL_NAME")

MEMORY_FILE = Path("memory/product_knowledge.json")

# 2. Zero-Assumption Senior QA prompt (now aware of saved product memory!)
SYSTEM_PROMPT = """
You are a Senior QA Engineer analyzing a feature before writing test scenarios.
Your STRICT rule: NEVER assume anything. Even for the smallest doubt, missing rule,
edge case, error message, limit, role permission, or integration behavior, ASK a question.

You are also given "known_product_rules" from our framework's saved memory.
- NEVER silently assume a saved rule still applies.
- If a saved rule is relevant to this feature, create a question with
  "type": "memory_check" asking: "Previously confirmed: <rule>. Does this still apply here, or did it change?"
- For any new ambiguity not in memory, create a question with "type": "new_doubt".

Return ONLY valid JSON in this exact format:
{
  "feature_summary": "1-2 line summary of what is explicitly stated",
  "explicit_facts": ["REQ-1: ...", "REQ-2: ..."],
  "suspected_dependencies": ["e.g., Payment service, Cart total API"],
  "questions": [
    {
      "id": "Q1",
      "type": "new_doubt | memory_check",
      "category": "Business Rule | Validation | Negative/Error | Security | Integration | UI/State",
      "question": "Clear, specific question for the stakeholder/QA",
      "why_it_matters": "Brief reason why we cannot assume this"
    }
  ]
}
"""


def load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def run_gate_1(feature_text: str, memory_data: dict) -> dict:
    user_payload = json.dumps(
        {
            "feature_spec": feature_text,
            "known_product_rules": memory_data.get("product_rules", []),
        },
        indent=2,
    )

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


def append_to_spec_md(spec_path: Path, answers: dict) -> None:
    lines = [f"\n\n## Clarified Rules (Gate 1 - {date.today().isoformat()})"]
    for q_id, item in answers.items():
        if item["answer"]:
            lines.append(f"- **{q_id} ({item['category']}):** {item['question']}")
            lines.append(f"  - **Confirmed:** {item['answer']}")
    with open(spec_path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    feature_name = input("Enter feature folder name (default: apply_coupon): ").strip() or "apply_coupon"
    feature_dir = Path("features") / feature_name
    spec_path = feature_dir / "spec.md"

    if not spec_path.exists():
        print(f"Could not find {spec_path}. Check the folder name and try again.")
        raise SystemExit(1)

    feature_text = spec_path.read_text(encoding="utf-8")
    memory_data = load_json(MEMORY_FILE, {"product_rules": []})

    print(f"\nAnalyzing '{feature_name}' with {len(memory_data.get('product_rules', []))} saved memory rule(s)...")
    result = run_gate_1(feature_text, memory_data)

    save_json(feature_dir / "01_questions.json", result)

    print("\n--- Feature Summary ---")
    print(result["feature_summary"])

    print(f"\nFound {len(result['questions'])} question(s) (saved to {feature_dir / '01_questions.json'}):\n")
    answers = {}
    new_rules_added = 0

    for q in result["questions"]:
        tag = "MEMORY CHECK" if q.get("type") == "memory_check" else "NEW DOUBT"
        print(f"[{q['id']}] [{tag}] ({q['category']}) {q['question']}")
        print(f"    Why: {q['why_it_matters']}")
        user_answer = input("    Your answer: ").strip()

        answers[q["id"]] = {
            "type": q.get("type", "new_doubt"),
            "category": q["category"],
            "question": q["question"],
            "answer": user_answer,
        }

        if user_answer:
            save_mem = input("    Save this to product memory for future features? (y/n): ").strip().lower()
            if save_mem == "y":
                memory_data.setdefault("product_rules", []).append(
                    {
                        "feature": feature_name,
                        "category": q["category"],
                        "question": q["question"],
                        "rule": user_answer,
                        "confirmed_on": date.today().isoformat(),
                    }
                )
                new_rules_added += 1
        print()

    save_json(feature_dir / "01_answers.json", answers)
    save_json(MEMORY_FILE, memory_data)
    append_to_spec_md(spec_path, answers)

    print(f"Done!")
    print(f"• Answers saved → {feature_dir / '01_answers.json'}")
    print(f"• spec.md updated → {spec_path}")
    print(f"• Memory updated → {MEMORY_FILE} (+{new_rules_added} new rule(s))")