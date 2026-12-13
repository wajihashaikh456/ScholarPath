from datetime import date
import asyncio

import pytest
import respx
from fastapi.testclient import TestClient
from httpx import Response

from app.engine.evaluate import evaluate, evaluate_criterion
from app.engine.models import DocumentRequirement, LanguageMin, MaxAge, MinGpa, Profile, Scholarship
from app.ingestion import fetch_official, validate_quotes
from app.main import app
import app.catalog as catalog_module


TODAY = date(2026, 12, 12)
SOURCE = "https://example.org/program"


def scholarship(*criteria, deadline=None, status="ACTIVE"):
    return Scholarship(
        id="test-program",
        name="Test program",
        owner="Test owner",
        source_url=SOURCE,
        verified_at=TODAY,
        deadline=deadline,
        status=status,
        trust_level="OFFICIAL",
        cycle="Test cycle 2026",
        criteria=list(criteria),
        cycle_reviewed_at=TODAY,
    )


def test_gpa_same_scale_boundary_and_scale_mismatch():
    criterion = MinGpa(id="gpa", kind="MIN_GPA", minimum=3.0, scale="4.0", source_quote="Minimum GPA 3.0", source_url=SOURCE)
    assert evaluate_criterion(criterion, Profile(degrees=[{"level": "BS", "cgpa": 3.0, "cgpa_scale": "4.0"}]), TODAY).status == "MET"
    assert evaluate_criterion(criterion, Profile(degrees=[{"level": "BS", "cgpa": 2.99, "cgpa_scale": "4.0"}]), TODAY).status == "NOT_MET"
    result = evaluate_criterion(criterion, Profile(degrees=[{"level": "BS", "cgpa": 3.9, "cgpa_scale": "5.0"}]), TODAY)
    assert result.status == "UNKNOWN"
    assert "no source-stated conversion" in result.reason


def test_age_inclusive_boundary_and_missing_value():
    criterion = MaxAge(id="age", kind="MAX_AGE", maximum=35, source_quote="Maximum age 35 years", source_url=SOURCE)
    assert evaluate_criterion(criterion, Profile(age=35), TODAY).status == "MET"
    assert evaluate_criterion(criterion, Profile(age=36), TODAY).status == "NOT_MET"
    assert evaluate_criterion(criterion, Profile(), TODAY).status == "UNKNOWN"


def test_overall_status_precedence_and_deadline_boundary():
    gpa = MinGpa(id="gpa", kind="MIN_GPA", minimum=3.0, scale="4.0", source_quote="Minimum GPA 3.0", source_url=SOURCE)
    open_program = scholarship(gpa, deadline=TODAY)
    assert evaluate(open_program, Profile(degrees=[{"level": "BS", "cgpa": 2.0, "cgpa_scale": "4.0"}]), TODAY).overall == "NOT_ELIGIBLE"
    assert evaluate(scholarship(gpa, deadline=date(2026, 12, 11)), Profile(), TODAY).overall == "CLOSED"
    assert evaluate(scholarship(gpa, status="CLOSED"), Profile(), TODAY).overall == "CLOSED"


def test_active_catalog_entry_requires_checked_official_cycle():
    with pytest.raises(ValueError, match="named cycle"):
        Scholarship(
            id="unchecked",
            name="Unchecked program",
            owner="Test owner",
            source_url=SOURCE,
            status="ACTIVE",
            trust_level="OFFICIAL",
            verified_at=TODAY,
        )


def test_active_catalog_entry_rejects_low_confidence_rules():
    criterion = MinGpa(
        id="gpa",
        kind="MIN_GPA",
        minimum=3,
        scale="4.0",
        source_quote="Minimum GPA 3.0 required",
        source_url=SOURCE,
        confidence=0.4,
    )
    with pytest.raises(ValueError, match="awaiting review"):
        scholarship(criterion)


def test_student_catalog_filters_manual_and_expired_cycles(monkeypatch):
    verified = scholarship()
    manual = scholarship(status="NEEDS_MANUAL")
    expired = scholarship(deadline=date(2026, 12, 11))
    monkeypatch.setattr(catalog_module, "load_catalog", lambda: [verified, manual, expired])
    monkeypatch.setattr(catalog_module, "local_today", lambda: TODAY)
    assert [item.id for item in catalog_module.load_verified_catalog()] == ["test-program"]


def test_language_section_scores_are_not_assumed():
    criterion = LanguageMin(id="lang", kind="LANGUAGE_MIN", min_by_test={"IELTS": 6.5}, min_section=6.0, source_quote="IELTS 6.5 with no band below 6.0", source_url=SOURCE)
    missing_sections = evaluate_criterion(criterion, Profile(language_scores={"IELTS": 7.0}), TODAY)
    assert missing_sections.status == "UNKNOWN"
    passing = evaluate_criterion(criterion, Profile(language_tests=[{"test": "IELTS", "overall": 6.5, "sections": {"r": 6.0, "w": 6.5}}]), TODAY)
    assert passing.status == "MET"


@pytest.mark.parametrize("minimum", [0.1, 2.0, 3.0, 3.999, 10.0])
@pytest.mark.parametrize("low,increment", [(0, 0), (0, 2.5), (2.99, 0.01), (3.0, 1.0), (9.0, 1.0)])
def test_improving_same_scale_gpa_never_removes_an_eligible_match(minimum, low, increment):
    criterion = MinGpa(id="gpa", kind="MIN_GPA", minimum=minimum, scale="4.0", source_quote="Minimum GPA is published", source_url=SOURCE)
    program = scholarship(criterion)
    lower = Profile(degrees=[{"level": "BS", "cgpa": low, "cgpa_scale": "4.0"}])
    higher = Profile(degrees=[{"level": "BS", "cgpa": low + increment, "cgpa_scale": "4.0"}])
    lower_eligible = evaluate(program, lower, TODAY).overall.value in {"ELIGIBLE", "LIKELY"}
    higher_eligible = evaluate(program, higher, TODAY).overall.value in {"ELIGIBLE", "LIKELY"}
    assert not lower_eligible or higher_eligible


def test_source_quote_contract_covers_criteria_and_documents():
    program = scholarship(MinGpa(id="gpa", kind="MIN_GPA", minimum=3, scale="4.0", source_quote="Minimum GPA 3.0", source_url=SOURCE))
    with pytest.raises(ValueError, match="source quote is absent"):
        validate_quotes(program, "An unrelated official page.")
    validate_quotes(program, "Eligibility: Minimum GPA 3.0 for all candidates.")


def test_source_quote_contract_rejects_missing_document_evidence():
    program = scholarship()
    program.required_documents = [DocumentRequirement(
        name="Transcript",
        source_quote="Official transcript is required",
        source_url=SOURCE,
    )]
    with pytest.raises(ValueError, match="Document Transcript"):
        validate_quotes(program, "Applications must be complete.")


def test_fetch_contract_rejects_unreviewed_host_and_redirect(monkeypatch):
    import app.ingestion as ingestion

    monkeypatch.setattr(ingestion, "official_domains", lambda: {"example.org"})

    async def run():
        with pytest.raises(ValueError, match="allowlist"):
            await fetch_official("https://other.example/program")
        with respx.mock(assert_all_called=True) as router:
            router.get("https://example.org/program").mock(return_value=Response(302, headers={"Location": "https://attacker.invalid/"}))
            with pytest.raises(ValueError, match="Redirects are not followed"):
                await fetch_official("https://example.org/program")

    asyncio.run(run())


def test_fetch_contract_extracts_text_and_hashes_source(monkeypatch):
    import app.ingestion as ingestion

    monkeypatch.setattr(ingestion, "official_domains", lambda: {"example.org"})

    async def run():
        with respx.mock(assert_all_called=True) as router:
            router.get("https://example.org/program").mock(return_value=Response(200, text="<html><script>ignored</script><p>Official eligibility rules</p></html>"))
            text, digest, _ = await fetch_official("https://example.org/program")
        assert text == "Official eligibility rules"
        assert len(digest) == 64

    asyncio.run(run())


def test_api_smoke_health_and_empty_catalog_e2e():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    response = client.get("/scholarships")
    assert response.status_code == 200
    assert response.json() == []
