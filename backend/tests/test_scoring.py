import pytest
from app.models.report import AnalysisCandidate
from app.services.scoring import ielts_practice_estimate, normalize_evidence, objective_metrics, toefl_raw_total, validate_candidate

TRANSCRIPT = "At first it was very difficult, but I kept practicing."

def candidate(evidence: str = "I kept practicing.", citations: list[str] | None = None) -> AnalysisCandidate:
    return AnalysisCandidate.model_validate({
        "raw_score_estimate": 4,
        "dimensions": [],
        "strengths": [{"text": "Persisted", "evidence": "I kept practicing."}],
        "improvements": [{"dimension": "fluency", "priority": 1, "evidence": evidence, "issue": "Issue", "suggestion": "Suggestion", "rewrite": "Rewrite", "next_drill": "Drill", "citation_ids": citations or ["chunk-1"]}],
        "confidence": "medium", "unassessed_dimensions": ["phoneme_accuracy"],
    })

def test_evidence_and_citation_whitelists() -> None:
    assert normalize_evidence("  At first   it was\n") == "At first it was"
    validate_candidate(candidate(), TRANSCRIPT, {"chunk-1"})
    with pytest.raises(ValueError, match="Evidence"):
        validate_candidate(candidate("not in transcript"), TRANSCRIPT, {"chunk-1"})
    with pytest.raises(ValueError, match="Unknown citation"):
        validate_candidate(candidate(citations=["other"]), TRANSCRIPT, {"chunk-1"})

def test_strength_evidence_must_also_be_continuous() -> None:
    value = candidate().model_dump()
    value["strengths"][0]["evidence"] = "invented"
    with pytest.raises(ValueError, match="Strength evidence"):
        validate_candidate(AnalysisCandidate.model_validate(value), TRANSCRIPT, {"chunk-1"})

def test_ielts_half_up_requires_four_dimensions() -> None:
    assert ielts_practice_estimate([6, 6.5, 6.5, 6.5]) == 6.5
    assert ielts_practice_estimate([5, 5, 5, 5.5]) == 5.0
    assert ielts_practice_estimate([5, 5, 5.5, 5.5]) == 5.5
    with pytest.raises(ValueError):
        ielts_practice_estimate([6, 6, 6])

def test_toefl_raw_total_requires_eleven_items() -> None:
    assert toefl_raw_total([4] * 11) == 44
    with pytest.raises(ValueError):
        toefl_raw_total([4] * 10)

def test_objective_metrics_use_real_duration() -> None:
    metrics = objective_metrics(30000, "one two three four")
    assert metrics["word_count"] == 4
    assert metrics["wpm"] == 8
