import re
from decimal import Decimal, ROUND_HALF_UP
from app.models.report import AnalysisCandidate

def normalize_evidence(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def validate_candidate(candidate: AnalysisCandidate, transcript: str, allowed_citations: set[str]) -> None:
    normalized_transcript = normalize_evidence(transcript)
    for strength in candidate.strengths:
        if normalize_evidence(strength.evidence) not in normalized_transcript:
            raise ValueError("Strength evidence is not present in final transcript")
    for item in candidate.improvements:
        if normalize_evidence(item.evidence) not in normalized_transcript:
            raise ValueError("Evidence is not present in final transcript")
        if not set(item.citation_ids).issubset(allowed_citations):
            raise ValueError("Unknown citation")

def ielts_practice_estimate(dimension_scores: list[float]) -> float:
    if len(dimension_scores) != 4 or any(not 0 <= score <= 9 for score in dimension_scores):
        raise ValueError("Four valid IELTS dimensions required")
    mean = sum(Decimal(str(score)) for score in dimension_scores) / Decimal(4)
    return float((mean * 2).quantize(Decimal("1"), rounding=ROUND_HALF_UP) / 2)

def toefl_raw_total(scores: list[float]) -> float:
    if len(scores) != 11 or any(not 0 <= score <= 5 for score in scores):
        raise ValueError("Eleven valid TOEFL item scores required")
    return sum(scores)

def objective_metrics(duration_ms: int, transcript: str) -> dict:
    words = re.findall(r"[A-Za-z]+(?:['-][A-Za-z]+)*", transcript)
    minutes = duration_ms / 60000
    return {
        "duration_ms": duration_ms,
        "word_count": len(words),
        "wpm": round(len(words) / minutes, 1) if minutes > 0 else None,
    }
