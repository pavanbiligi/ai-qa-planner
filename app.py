import csv
import io
import json
from datetime import date
from pathlib import Path

import streamlit as st

from pipeline.llm_cache import call_llm_deterministic
from pipeline.step4_eval import evaluate

BASE_DIR = Path(__file__).resolve().parent
FEATURES_DIR = BASE_DIR / "features"
MEMORY_FILE = BASE_DIR / "memory" / "product_knowledge.json"
SKILLS_DIR = BASE_DIR / "skills"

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

PROMPT_STEP_1 = """
You are a Senior QA Engineer analyzing a feature before writing test scenarios.
Your STRICT rule: NEVER assume anything. Even for the smallest doubt, missing rule,
edge case, error message, limit, role permission, or integration behavior, ASK a question.

You are also given "known_product_rules" from our framework's saved memory.
- NEVER silently assume a saved rule still applies.
- If a saved rule is relevant, create a question with "type": "memory_check" asking:
  "Previously confirmed: <rule>. Does this still apply here, or did it change?"
- For any new ambiguity not in memory, create a question with "type": "new_doubt".

Return ONLY valid JSON:
{
  "feature_summary": "1-2 line summary of what is explicitly stated",
  "explicit_facts": ["REQ-1: ...", "REQ-2: ..."],
  "suspected_dependencies": ["e.g., Payment service, Cart total API"],
  "questions": [
    {
      "id": "Q1",
      "type": "new_doubt | memory_check",
      "category": "Business Rule | Validation | Negative/Error | Security | Integration | UI/State",
      "question": "Clear, specific question",
      "why_it_matters": "Brief reason why we cannot assume this"
    }
  ]
}
"""

PROMPT_STEP_2 = """
You are a Senior QA Engineer creating a high-level Test Scenario Matrix
BEFORE writing detailed test cases.

RULES:
1. Rely ONLY on the explicit facts, spec, and confirmed QA answers. DO NOT invent rules.
2. Flag any blank or unclear answer in "unresolved_notes" instead of assuming.
3. Choose applicable categories (Positive, Negative, Boundary, State-Transition,
   Integration, E2E, Regression, Security) and justify each choice.
4. Use the provided QA Skills checklists for deep coverage.
5. Write concise ONE-LINE scenarios (no full test steps yet).

Return ONLY valid JSON:
{
  "selected_categories": [{"category": "Positive", "reason": "Why it applies"}],
  "unresolved_notes": ["Any unclear item flagged instead of assumed"],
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

PROMPT_STEP_3 = """
You are a Senior QA Engineer expanding APPROVED high-level test scenarios into
detailed, execution-ready manual test cases.

STRICT RULES:
1. Generate test cases ONLY for the approved scenarios provided. Do NOT invent extras.
2. Cover EVERY approved scenario ID at least once.
3. Rely strictly on the spec and confirmed QA answers. Never write vague expected
   results like "works correctly" or "as expected".
4. Number steps clearly (1. ..., 2. ..., 3. ...).

Return ONLY valid JSON:
{
  "test_cases": [
    {
      "id": "TC-001",
      "scenario_id": "SC-01",
      "category": "Positive",
      "priority": "High",
      "traceability": "REQ-1 / Q1",
      "title": "Clear test case title",
      "preconditions": "Required setup/state",
      "test_data": "Specific input values",
      "steps": "1. Step one\\n2. Step two",
      "expected_result": "Specific, verifiable outcome"
    }
  ]
}
"""


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_skills() -> dict:
    if not SKILLS_DIR.exists():
        return {}
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted(SKILLS_DIR.glob("*.md"))}


def test_cases_to_csv_bytes(test_cases: list) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for tc in test_cases:
        writer.writerow({col: tc.get(col, "") for col in CSV_COLUMNS})
    return buf.getvalue().encode("utf-8-sig")


# ---------- UI Setup ----------
st.set_page_config(page_title="AI QA Test Case Planner", layout="wide")
st.title("AI QA Test Case Planner")
st.caption("Zero-assumption Gate 1 → Scenario Gate 2 → Detailed Test Cases → Evaluation (deterministic + cached)")

# Sidebar: feature picker + creator
with st.sidebar:
    st.header("Feature")
    FEATURES_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(p.name for p in FEATURES_DIR.iterdir() if p.is_dir())
    selected = st.selectbox("Select existing feature", existing if existing else ["(none)"])

    with st.expander("➕ Create new feature"):
        new_name = st.text_input("Folder name (no spaces)", placeholder="remove_coupon").strip()
        new_spec = st.text_area("Initial feature spec", height=120)
        if st.button("Create Feature"):
            if new_name and new_spec:
                new_dir = FEATURES_DIR / new_name
                new_dir.mkdir(parents=True, exist_ok=True)
                (new_dir / "spec.md").write_text(new_spec, encoding="utf-8")
                st.success(f"Created features/{new_name}/spec.md")
                st.rerun()
            else:
                st.warning("Enter both a folder name and spec.")

    memory_data = load_json(MEMORY_FILE, {"product_rules": []})
    st.divider()
    st.metric("Saved Product Memory Rules", len(memory_data.get("product_rules", [])))
    st.metric("Loaded QA Skills", len(load_skills()))
    use_cache = st.checkbox("Use deterministic cache", value=True)

if selected == "(none)":
    st.info("Create a feature in the sidebar to begin.")
    st.stop()

feature_dir = FEATURES_DIR / selected
spec_path = feature_dir / "spec.md"
q_path = feature_dir / "01_questions.json"
a_path = feature_dir / "01_answers.json"
sc_draft_path = feature_dir / "02_scenarios.json"
sc_approved_path = feature_dir / "02_scenarios_approved.json"
tc_path = feature_dir / "03_test_cases.json"
csv_path = feature_dir / "03_test_cases.csv"
eval_path = feature_dir / "04_eval_report.json"

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Gate 1: Questions",
    "2. Gate 2: Scenarios",
    "3. Test Cases & CSV",
    "4. Evaluation",
    "Memory & Spec",
])

# ---------- TAB 1: GATE 1 ----------
with tab1:
    spec_text = spec_path.read_text(encoding="utf-8") if spec_path.exists() else ""
    st.subheader(f"Feature Spec: `{selected}/spec.md`")
    edited_spec = st.text_area("Spec content", value=spec_text, height=180, key=f"spec_{selected}")
    col_a, col_b = st.columns([1, 2])
    with col_a:
        if st.button("Save Spec Changes"):
            spec_path.write_text(edited_spec, encoding="utf-8")
            st.success("spec.md saved!")
    with col_b:
        if st.button("Analyze Feature (Run Gate 1)", type="primary"):
            spec_path.write_text(edited_spec, encoding="utf-8")
            payload = json.dumps(
                {"feature_spec": edited_spec, "known_product_rules": memory_data.get("product_rules", [])},
                indent=2,
            )
            with st.spinner("Checking for doubts & saved memory rules..."):
                result = call_llm_deterministic(PROMPT_STEP_1, payload, use_cache=use_cache)
            save_json(q_path, result)
            st.success("Gate 1 questions generated!")
            st.rerun()

    gate1_data = load_json(q_path, None)
    saved_answers = load_json(a_path, {})

    if gate1_data:
        st.info(f"**Summary:** {gate1_data.get('feature_summary', '')}")
        with st.form(f"gate1_form_{selected}"):
            new_answers = {}
            save_flags = {}
            for q in gate1_data.get("questions", []):
                qid = q["id"]
                badge = "🧠 MEMORY CHECK" if q.get("type") == "memory_check" else "❓ NEW DOUBT"
                st.markdown(f"**[{qid}] {badge} ({q['category']})** — {q['question']}")
                st.caption(f"Why it matters: {q['why_it_matters']}")
                default_val = saved_answers.get(qid, {}).get("answer", "")
                ans = st.text_input(f"Answer for {qid}", value=default_val, key=f"ans_{selected}_{qid}")
                save_mem = st.checkbox("Save to product memory for future features", key=f"mem_{selected}_{qid}")
                new_answers[qid] = {
                    "type": q.get("type", "new_doubt"),
                    "category": q["category"],
                    "question": q["question"],
                    "answer": ans.strip(),
                }
                save_flags[qid] = save_mem
                st.divider()

            if st.form_submit_button("Save Answers & Update spec.md", type="primary"):
                save_json(a_path, new_answers)
                # Append clarified rules to spec.md
                lines = [f"\n\n## Clarified Rules (Gate 1 - {date.today().isoformat()})"]
                added_mem = 0
                for qid, item in new_answers.items():
                    if item["answer"]:
                        lines.append(f"- **{qid} ({item['category']}):** {item['question']}")
                        lines.append(f"  - **Confirmed:** {item['answer']}")
                        if save_flags[qid]:
                            memory_data.setdefault("product_rules", []).append({
                                "feature": selected,
                                "category": item["category"],
                                "question": item["question"],
                                "rule": item["answer"],
                                "confirmed_on": date.today().isoformat(),
                            })
                            added_mem += 1
                with open(spec_path, "a", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
                save_json(MEMORY_FILE, memory_data)
                st.success(f"Saved answers, updated spec.md, and added {added_mem} rule(s) to memory!")

# ---------- TAB 2: GATE 2 ----------
with tab2:
    st.subheader("High-Level Test Scenarios (Review before generating test cases)")
    if st.button("Generate Draft Scenarios (Run Step 2)", type="primary"):
        if not (q_path.exists() and a_path.exists()):
            st.error("Complete Gate 1 first.")
        else:
            payload = json.dumps(
                {
                    "feature_spec": spec_path.read_text(encoding="utf-8"),
                    "explicit_facts": load_json(q_path, {}).get("explicit_facts", []),
                    "suspected_dependencies": load_json(q_path, {}).get("suspected_dependencies", []),
                    "qa_answers": load_json(a_path, {}),
                    "qa_skills": load_skills(),
                },
                indent=2,
            )
            with st.spinner("Applying QA skills & building scenario matrix..."):
                sc_data = call_llm_deterministic(PROMPT_STEP_2, payload, use_cache=use_cache)
            save_json(sc_draft_path, sc_data)
            st.success("Draft scenarios created!")
            st.rerun()

    draft_data = load_json(sc_draft_path, None)
    if draft_data:
        with st.expander("Selected Test Categories"):
            for c in draft_data.get("selected_categories", []):
                st.markdown(f"- **{c['category']}**: {c['reason']}")
        if draft_data.get("unresolved_notes"):
            st.warning("Unresolved notes (not assumed): " + "; ".join(draft_data["unresolved_notes"]))

        edited_rows = st.data_editor(
            draft_data.get("scenarios", []),
            num_rows="dynamic",
            use_container_width=True,
            key=f"sc_editor_{selected}",
        )
        if st.button("Approve Scenarios & Update spec.md", type="primary"):
            approved = {**draft_data, "scenarios": edited_rows}
            save_json(sc_draft_path, approved)
            save_json(sc_approved_path, approved)
            lines = [f"\n\n## Approved Scenarios (Gate 2 - {date.today().isoformat()})"]
            for sc in edited_rows:
                lines.append(
                    f"- **{sc.get('id','')}** [{sc.get('category','')} | {sc.get('priority','')} | {sc.get('traceability','')}] {sc.get('title','')}"
                )
            with open(spec_path, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            st.success(f"Approved {len(edited_rows)} scenario(s) and updated spec.md!")

# ---------- TAB 3: TEST CASES ----------
with tab3:
    st.subheader("Detailed Test Cases & CSV Export")
    if st.button("Generate Full Test Cases (Run Step 3)", type="primary"):
        if not sc_approved_path.exists():
            st.error("Approve scenarios in Gate 2 first.")
        else:
            payload = json.dumps(
                {
                    "feature_spec": spec_path.read_text(encoding="utf-8"),
                    "qa_answers": load_json(a_path, {}),
                    "approved_scenarios": load_json(sc_approved_path, {}).get("scenarios", []),
                },
                indent=2,
            )
            with st.spinner("Expanding approved scenarios into test cases..."):
                tc_data = call_llm_deterministic(PROMPT_STEP_3, payload, use_cache=use_cache)
            save_json(tc_path, tc_data)
            csv_path.write_bytes(test_cases_to_csv_bytes(tc_data.get("test_cases", [])))
            st.success(f"Generated {len(tc_data.get('test_cases', []))} test cases!")
            st.rerun()

    tc_data = load_json(tc_path, None)
    if tc_data:
        cases = tc_data.get("test_cases", [])
        st.dataframe(cases, use_container_width=True)
        st.download_button(
            "Download 03_test_cases.csv",
            data=test_cases_to_csv_bytes(cases),
            file_name=f"{selected}_test_cases.csv",
            mime="text/csv",
            type="primary",
        )

# ---------- TAB 4: EVALUATION ----------
with tab4:
    st.subheader("Automated AI Quality Scorecard")
    if st.button("Run Evaluation (Step 4)", type="primary"):
        if not (sc_approved_path.exists() and tc_path.exists()):
            st.error("Complete Steps 2 and 3 first.")
        else:
            report = evaluate(
                load_json(sc_approved_path, {}).get("scenarios", []),
                load_json(tc_path, {}).get("test_cases", []),
            )
            save_json(eval_path, report)
            st.rerun()

    report = load_json(eval_path, None)
    if report:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Overall Score", f"{report['score']} / 100")
        c2.metric("Scenario Coverage", f"{report['covered_scenarios']} / {report['total_scenarios']}")
        c3.metric("Duplicates", len(report["duplicate_titles"]))
        c4.metric("Vague Expected", len(report["vague_expected_results"]))
        if report["missing_scenarios"]:
            st.error(f"Missing scenarios: {', '.join(report['missing_scenarios'])}")
        if report["incomplete_cases"]:
            st.warning(f"Incomplete cases: {', '.join(report['incomplete_cases'])}")
        if report["vague_expected_results"]:
            st.warning(f"Vague expected results: {', '.join(report['vague_expected_results'])}")
        if report["missing_categories"]:
            st.warning(f"Missing categories: {', '.join(report['missing_categories'])}")

# ---------- TAB 5: MEMORY & SPEC ----------
with tab5:
    st.subheader("Saved Product Memory (`memory/product_knowledge.json`)")
    st.dataframe(memory_data.get("product_rules", []), use_container_width=True)
    st.subheader(f"Living Spec (`features/{selected}/spec.md`)")
    st.markdown(spec_path.read_text(encoding="utf-8") if spec_path.exists() else "")