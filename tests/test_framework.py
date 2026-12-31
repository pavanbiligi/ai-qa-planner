import pytest
from pydantic import ValidationError

from pipeline.config import validate_feature_name
from pipeline.memory import add_rule, load_memory
from pipeline.schemas import Gate1Output, Step3Output
from pipeline.step4_eval import evaluate
from pipeline.storage import atomic_write_json, read_json


def test_validate_feature_name_valid():
    assert validate_feature_name("apply_coupon") == "apply_coupon"
    assert validate_feature_name("  Remove-Coupon-2 ") == "remove-coupon-2"


@pytest.mark.parametrize("bad_name", ["../secret", "apply coupon", "a", "foo/bar", "bad@name"])
def test_validate_feature_name_blocks_unsafe(bad_name):
    with pytest.raises(ValueError):
        validate_feature_name(bad_name)


def test_schema_validation_catches_missing_fields():
    with pytest.raises(ValidationError):
        Gate1Output.model_validate({"explicit_facts": []})

    with pytest.raises(ValidationError):
        Step3Output.model_validate({"test_cases": [{"id": "TC-001"}]})


def test_atomic_write_creates_history_backup(tmp_path):
    target = tmp_path / "sample.json"
    atomic_write_json(target, {"v": 1}, keep_history=True)
    atomic_write_json(target, {"v": 2}, keep_history=True)

    assert read_json(target, {}) == {"v": 2}
    backups = list((tmp_path / "history").glob("sample_*.json"))
    assert len(backups) == 1
    assert read_json(backups[0], {}) == {"v": 1}


def test_memory_assigns_id_and_blocks_duplicates(tmp_path):
    mem_file = tmp_path / "memory.json"
    added1, rule1 = add_rule("apply_coupon", "Validation", "Max length?", "10 chars", path=mem_file)
    added2, rule2 = add_rule("remove_coupon", "Validation", "max length?", "10 chars", path=mem_file)

    assert added1 is True
    assert rule1["id"] == "RULE-001"
    assert added2 is False
    assert rule2["id"] == "RULE-001"
    assert len(load_memory(mem_file)["product_rules"]) == 1


def test_eval_detects_coverage_ids_categories_and_ratio():
    scenarios = [
        {"id": "SC-01", "category": "Positive"},
        {"id": "SC-02", "category": "Negative"},
    ]
    test_cases = [
        {
            "id": "TC-001",
            "scenario_id": "SC-01",
            "category": "Positive",
            "priority": "High",
            "traceability": "REQ-1",
            "title": "Apply valid coupon",
            "preconditions": "Cart has item",
            "test_data": "SAVE123456",
            "steps": "1. Enter code\n2. Click Apply",
            "expected_result": "Discount applied to order total",
        },
        {
            "id": "TC-001",  # duplicate ID
            "scenario_id": "SC-99",  # orphan ref
            "category": "MadeUpCategory",  # invalid category
            "priority": "Low",
            "traceability": "",  # missing traceability
            "title": "Apply valid coupon",  # duplicate title
            "preconditions": "Cart has item",
            "test_data": "BAD",
            "steps": "1. Enter bad code",
            "expected_result": "Works correctly",  # vague phrase
        },
    ]

    report = evaluate(scenarios, test_cases)
    assert report["missing_scenarios"] == ["SC-02"]
    assert report["orphan_scenario_refs"] == ["SC-99"]
    assert report["duplicate_tc_ids"] == ["TC-001"]
    assert report["invalid_categories"] == ["TC-001:MadeUpCategory"]
    assert report["missing_traceability"] == ["TC-001"]
    assert report["vague_expected_results"] == ["TC-001"]
    assert report["scenario_to_tc_ratio"] == 1.0
    assert report["score"] < 100