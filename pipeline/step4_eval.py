from pipeline.config import VALID_CATEGORIES, get_feature_dir
from pipeline.storage import atomic_write_json, read_json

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
VALID_CATS_LOWER = {c.lower() for c in VALID_CATEGORIES}


def _find_duplicate_values(values: list) -> list:
    seen, dups = set(), set()
    for val in values:
        key = str(val).strip()
        if not key:
            continue
        if key in seen:
            dups.add(key)
        seen.add(key)
    return sorted(dups)


def evaluate(approved_scenarios: list, test_cases: list) -> dict:
    approved_ids = [sc.get("id", "") for sc in approved_scenarios]
    approved_id_set = set(approved_ids)
    tc_ids = [tc.get("id", "") for tc in test_cases]
    covered_id_set = {tc.get("scenario_id", "") for tc in test_cases}

    missing_scenarios = sorted(approved_id_set - covered_id_set)
    orphan_scenario_refs = sorted(covered_id_set - approved_id_set - {""})
    duplicate_scenario_ids = _find_duplicate_values(approved_ids)
    duplicate_tc_ids = _find_duplicate_values(tc_ids)

    approved_cats = {sc.get("category", "").strip().lower() for sc in approved_scenarios if sc.get("category")}
    covered_cats = {tc.get("category", "").strip().lower() for tc in test_cases if tc.get("category")}
    missing_categories = sorted(approved_cats - covered_cats)

    invalid_categories = sorted({
        f"{tc.get('id', 'UNKNOWN')}:{tc.get('category', '')}"
        for tc in test_cases
        if tc.get("category", "").strip().lower() not in VALID_CATS_LOWER
    })

    missing_traceability = [
        tc.get("id", "UNKNOWN")
        for tc in test_cases
        if not str(tc.get("traceability", "")).strip()
    ]

    incomplete = []
    vague = []
    seen_titles = set()
    duplicate_titles = []

    for tc in test_cases:
        tc_id = tc.get("id", "UNKNOWN")
        missing_fields = [f for f in REQUIRED_FIELDS if not str(tc.get(f, "")).strip()]
        if missing_fields:
            incomplete.append(f"{tc_id} (missing: {', '.join(missing_fields)})")

        exp = str(tc.get("expected_result", "")).lower()
        if any(phrase in exp for phrase in VAGUE_PHRASES):
            vague.append(tc_id)

        title_key = str(tc.get("title", "")).strip().lower()
        if title_key in seen_titles:
            duplicate_titles.append(tc_id)
        seen_titles.add(title_key)

    ratio = round(len(test_cases) / len(approved_id_set), 2) if approved_id_set else 0.0

    # 100-point rubric
    score = 100
    if approved_id_set:
        score -= int(30 * (len(missing_scenarios) / len(approved_id_set)))
    score -= min(15, len(orphan_scenario_refs) * 5)
    score -= min(15, (len(duplicate_tc_ids) + len(duplicate_scenario_ids)) * 5)
    score -= min(15, len(incomplete) * 5)
    score -= min(15, len(vague) * 5)
    score -= min(10, len(duplicate_titles) * 5)
    score -= min(10, len(invalid_categories) * 5)
    score -= min(10, len(missing_traceability) * 5)
    score = max(0, score)

    return {
        "total_scenarios": len(approved_id_set),
        "covered_scenarios": len(approved_id_set & covered_id_set),
        "total_test_cases": len(test_cases),
        "scenario_to_tc_ratio": ratio,
        "missing_scenarios": missing_scenarios,
        "orphan_scenario_refs": orphan_scenario_refs,
        "duplicate_scenario_ids": duplicate_scenario_ids,
        "duplicate_tc_ids": duplicate_tc_ids,
        "missing_categories": missing_categories,
        "invalid_categories": invalid_categories,
        "missing_traceability": missing_traceability,
        "incomplete_cases": incomplete,
        "vague_expected_results": vague,
        "duplicate_titles": duplicate_titles,
        "score": score,
    }


if __name__ == "__main__":
    name = input("Enter feature folder name (default: apply_coupon): ").strip() or "apply_coupon"
    feature_dir = get_feature_dir(name)

    scenarios = read_json(feature_dir / "02_scenarios_approved.json", {}).get("scenarios", [])
    test_cases = read_json(feature_dir / "03_test_cases.json", {}).get("test_cases", [])
    report = evaluate(scenarios, test_cases)

    report_path = feature_dir / "04_eval_report.json"
    atomic_write_json(report_path, report, keep_history=True)

    print(f"\n=== Evaluation Report: {name} ===")
    print(f"Scenario Coverage:     {report['covered_scenarios']}/{report['total_scenarios']}")
    print(f"Scenario→TC Ratio:     {report['scenario_to_tc_ratio']}")
    print(f"Duplicate IDs:         SC={len(report['duplicate_scenario_ids'])}, TC={len(report['duplicate_tc_ids'])}")
    print(f"Orphan Scenario Refs:  {len(report['orphan_scenario_refs'])}")
    print(f"Invalid Categories:    {len(report['invalid_categories'])}")
    print(f"Missing Traceability:  {len(report['missing_traceability'])}")
    print(f"Vague Expected:        {len(report['vague_expected_results'])}")
    print(f"Duplicate Titles:      {len(report['duplicate_titles'])}")
    print(f"Overall Score:         {report['score']} / 100")
    print(f"\nSaved → {report_path}")