import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REQUIRED_FIELDS = [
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
VAGUE_PHRASES = [
    "works correctly",
    "works properly",
    "as expected",
    "behaves correctly",
    "should work",
]


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate(approved_scenarios: list, test_cases: list) -> dict:
    approved_ids = {sc["id"] for sc in approved_scenarios}
    covered_ids = {tc.get("scenario_id") for tc in test_cases}
    missing_ids = sorted(approved_ids - covered_ids)

    approved_cats = {sc.get("category", "").strip().lower() for sc in approved_scenarios if sc.get("category")}
    covered_cats = {tc.get("category", "").strip().lower() for tc in test_cases if tc.get("category")}
    missing_cats = sorted(approved_cats - covered_cats)

    incomplete = []
    vague = []
    seen_titles = set()
    duplicates = []

    for tc in test_cases:
        tc_id = tc.get("id", "UNKNOWN")
        # 1. Check required fields are filled
        missing_fields = [f for f in REQUIRED_FIELDS if not str(tc.get(f, "")).strip()]
        if missing_fields:
            incomplete.append(f"{tc_id} (missing: {', '.join(missing_fields)})")

        # 2. Check vague expected results
        exp = str(tc.get("expected_result", "")).lower()
        if any(phrase in exp for phrase in VAGUE_PHRASES):
            vague.append(tc_id)

        # 3. Check duplicate titles
        title_key = str(tc.get("title", "")).strip().lower()
        if title_key in seen_titles:
            duplicates.append(tc_id)
        seen_titles.add(title_key)

    # Calculate simple 100-point score
    score = 100
    if approved_ids:
        score -= int(35 * (len(missing_ids) / len(approved_ids)))
    if test_cases:
        score -= min(25, len(incomplete) * 5)
        score -= min(20, len(vague) * 5)
        score -= min(20, len(duplicates) * 10)
    score = max(0, score)

    return {
        "total_scenarios": len(approved_ids),
        "covered_scenarios": len(approved_ids & covered_ids),
        "missing_scenarios": missing_ids,
        "total_test_cases": len(test_cases),
        "missing_categories": missing_cats,
        "incomplete_cases": incomplete,
        "vague_expected_results": vague,
        "duplicate_titles": duplicates,
        "score": score,
    }


if __name__ == "__main__":
    feature_name = input("Enter feature folder name (default: apply_coupon): ").strip() or "apply_coupon"
    feature_dir = BASE_DIR / "features" / feature_name

    sc_path = feature_dir / "02_scenarios_approved.json"
    tc_path = feature_dir / "03_test_cases.json"

    for p in (sc_path, tc_path):
        if not p.exists():
            print(f"Missing required file: {p}. Run Steps 2 & 3 first.")
            raise SystemExit(1)

    scenarios = load_json(sc_path).get("scenarios", [])
    test_cases = load_json(tc_path).get("test_cases", [])
    report = evaluate(scenarios, test_cases)

    report_path = feature_dir / "04_eval_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\n=== Evaluation Report: {feature_name} ===")
    cov_tag = "PASS" if not report["missing_scenarios"] else "FAIL"
    comp_tag = "PASS" if not report["incomplete_cases"] else "WARN"
    dup_tag = "PASS" if not report["duplicate_titles"] else "WARN"
    vague_tag = "PASS" if not report["vague_expected_results"] else "WARN"
    cat_tag = "PASS" if not report["missing_categories"] else "WARN"

    print(f"[{cov_tag}] Scenario Coverage:  {report['covered_scenarios']}/{report['total_scenarios']}")
    print(f"[{comp_tag}] Field Completeness: {report['total_test_cases'] - len(report['incomplete_cases'])}/{report['total_test_cases']}")
    print(f"[{dup_tag}] Duplicate Titles:   {len(report['duplicate_titles'])}")
    print(f"[{vague_tag}] Vague Expected:     {len(report['vague_expected_results'])}")
    print(f"[{cat_tag}] Missing Categories: {len(report['missing_categories'])}")
    print(f"Overall Score: {report['score']} / 100")

    for label, key in [
        ("Missing scenarios", "missing_scenarios"),
        ("Incomplete cases", "incomplete_cases"),
        ("Duplicate titles", "duplicate_titles"),
        ("Vague expected", "vague_expected_results"),
        ("Missing categories", "missing_categories"),
    ]:
        if report[key]:
            print(f"  → {label}: {', '.join(report[key])}")

    print(f"\nSaved → {report_path}")