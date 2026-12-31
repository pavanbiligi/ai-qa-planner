from typing import List, Literal
from pydantic import BaseModel, Field


class QuestionItem(BaseModel):
    id: str
    type: Literal["new_doubt", "memory_check"] = "new_doubt"
    category: str
    question: str
    why_it_matters: str


class Gate1Output(BaseModel):
    feature_summary: str
    explicit_facts: List[str] = Field(default_factory=list)
    suspected_dependencies: List[str] = Field(default_factory=list)
    questions: List[QuestionItem] = Field(default_factory=list)


class CategoryChoice(BaseModel):
    category: str
    reason: str


class ScenarioItem(BaseModel):
    id: str
    category: str
    priority: str
    traceability: str
    title: str


class Gate2Output(BaseModel):
    selected_categories: List[CategoryChoice] = Field(default_factory=list)
    unresolved_notes: List[str] = Field(default_factory=list)
    scenarios: List[ScenarioItem] = Field(default_factory=list)


class TestCaseItem(BaseModel):
    id: str
    scenario_id: str
    category: str
    priority: str
    traceability: str
    title: str
    preconditions: str
    test_data: str
    steps: str
    expected_result: str


class Step3Output(BaseModel):
    test_cases: List[TestCaseItem] = Field(default_factory=list)