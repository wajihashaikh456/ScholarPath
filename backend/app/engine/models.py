from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


class CriterionStatus(StrEnum):
    MET = "MET"
    NOT_MET = "NOT_MET"
    UNKNOWN = "UNKNOWN"
    NOT_CHECKABLE = "NOT_CHECKABLE"


class OverallStatus(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    LIKELY = "LIKELY"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    CLOSED = "CLOSED"


class Degree(BaseModel):
    level: str
    field: str | None = None
    institution: str | None = None
    cgpa: float | None = Field(default=None, ge=0)
    cgpa_scale: str | None = None
    completed: bool = False
    graduation_year: int | None = None


class LanguageTest(BaseModel):
    test: str
    overall: float | None = Field(default=None, ge=0)
    sections: dict[str, float] = Field(default_factory=dict)
    taken_on: date | None = None


class Profile(BaseModel):
    date_of_birth: date | None = None
    nationality: str | None = None
    gender: str | None = None
    age: int | None = Field(default=None, ge=0)
    degrees: list[Degree] = Field(default_factory=list)
    language_scores: dict[str, float] = Field(default_factory=dict)
    language_tests: list[LanguageTest] = Field(default_factory=list)
    work_experience_years: float | None = Field(default=None, ge=0)
    research_months: int = Field(default=0, ge=0)
    publications: int = Field(default=0, ge=0)
    awards: list[str] = Field(default_factory=list)
    volunteering_months: int = Field(default=0, ge=0)
    leadership_roles: list[str] = Field(default_factory=list)
    financial_need: bool | None = None
    prior_scholarships: list[str] = Field(default_factory=list)
    documents_ready: dict[str, bool] = Field(default_factory=dict)
    recommendation_letters: int = Field(default=0, ge=0)
    target_level: str | None = None
    target_fields: list[str] = Field(default_factory=list)
    target_countries: list[str] = Field(default_factory=list)
    documents: list[str] = Field(default_factory=list)


class CriterionBase(BaseModel):
    id: str
    kind: str
    hard: bool = True
    source_quote: str = Field(min_length=10)
    source_url: HttpUrl
    confidence: float = Field(default=1.0, ge=0, le=1)
    needs_review: bool = False


class MinGpa(CriterionBase):
    kind: Literal["MIN_GPA"]
    minimum: float
    scale: str
    applies_to: Literal["last_degree", "any_degree"] = "last_degree"


class DegreeRequired(CriterionBase):
    kind: Literal["DEGREE_REQUIRED"]
    level: str
    final_year_ok: bool = False


class MinAge(CriterionBase):
    kind: Literal["MIN_AGE"]
    minimum: int


class MaxAge(CriterionBase):
    kind: Literal["MAX_AGE"]
    maximum: int


class Nationality(CriterionBase):
    kind: Literal["NATIONALITY"]
    allowed: list[str]
    excluded: list[str] = Field(default_factory=list)


class FieldRule(CriterionBase):
    kind: Literal["FIELD"]
    allowed: list[str]


class LanguageMin(CriterionBase):
    kind: Literal["LANGUAGE_MIN"]
    test: str | None = None
    minimum: float | None = None
    min_by_test: dict[str, float] = Field(default_factory=dict)
    min_section: float | None = None
    validity_years: int | None = None
    waiver_text: str | None = None


class WorkExperience(CriterionBase):
    kind: Literal["WORK_EXPERIENCE"]
    minimum_years: float = 0
    min_years: float | None = None


class FreeText(CriterionBase):
    kind: Literal["FREE_TEXT"]
    requirement: str = ""
    statement: str | None = None


class DocumentRequirement(BaseModel):
    name: str
    source_quote: str = Field(min_length=10)
    source_url: HttpUrl
    confidence: float = Field(default=1.0, ge=0, le=1)
    needs_review: bool = False


Criterion = Annotated[
    MinGpa | MinAge | MaxAge | DegreeRequired | Nationality | FieldRule | LanguageMin | WorkExperience | FreeText,
    Field(discriminator="kind"),
]


class Scholarship(BaseModel):
    id: str
    name: str
    owner: str
    source_url: HttpUrl
    status: Literal["ACTIVE", "CLOSED", "STALE", "NEEDS_MANUAL"] = "NEEDS_MANUAL"
    trust_level: Literal["OFFICIAL", "VERIFIED_THIRD_PARTY", "UNVERIFIED"] = "UNVERIFIED"
    fee_warning: bool = False
    trust_notes: list[str] = Field(default_factory=list)
    deadline: date | None = None
    cycle: str | None = None
    verified_at: date | None = None
    cycle_reviewed_at: date | None = None
    essay_word_limit: int | None = Field(default=None, gt=0)
    required_documents: list[DocumentRequirement] = Field(default_factory=list)
    criteria: list[Criterion] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_criterion_ids(self):
        ids = [criterion.id for criterion in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("Criterion ids must be unique within a scholarship")
        if self.status == "ACTIVE" and not (
            self.trust_level == "OFFICIAL"
            and self.cycle
            and self.verified_at
            and self.cycle_reviewed_at
        ):
            raise ValueError("ACTIVE programs require official trust, a named cycle, and source/cycle review dates")
        if self.status == "ACTIVE" and self.cycle_reviewed_at > self.verified_at:
            raise ValueError("Cycle review date cannot be later than the source verification date")
        if self.status == "ACTIVE" and (
            any(item.needs_review or item.confidence < 0.7 for item in self.criteria)
            or any(item.needs_review or item.confidence < 0.7 for item in self.required_documents)
        ):
            raise ValueError("ACTIVE programs cannot contain criteria or documents awaiting review")
        return self


class CriterionResult(BaseModel):
    criterion_id: str
    kind: str
    status: CriterionStatus
    student_value: str | float | int | None = None
    reason: str
    source_quote: str
    source_url: HttpUrl


class MatchResult(BaseModel):
    scholarship_id: str
    scholarship_name: str
    overall: OverallStatus
    deadline: date | None
    verified_at: date | None
    catalog_status: str = "ACTIVE"
    trust_level: str = "UNVERIFIED"
    fee_warning: bool = False
    trust_notes: list[str] = Field(default_factory=list)
    criteria: list[CriterionResult]


class PlanItem(BaseModel):
    scholarship_id: str
    scholarship_name: str
    item: str
    target_date: date | None
    status: str
    source_quote: str | None = None
    source_url: HttpUrl | None = None


class GapAction(BaseModel):
    change: dict[str, str | float | int]
    unlocks: list[str]
    feasible_unlocks: list[str]
    unknown_timing: list[str]
    effort_weeks: int
    priority_score: float
