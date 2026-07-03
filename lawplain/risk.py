"""Clause risk scoring using heuristics and sentence-transformer similarity."""

from dataclasses import dataclass, field

from lawplain.patterns import RISK_KEYWORDS, RISKY_CLAUSE_TEMPLATES


@dataclass
class RiskFlag:
    category: str
    severity: str
    reason: str
    matched_template: str = ""


@dataclass
class ClauseRisk:
    score: float
    severity: str
    flags: list[RiskFlag] = field(default_factory=list)


_model = None
_template_embeddings = None
_model_available = False
_model_load_attempted = False


def _try_load_model():
    global _model, _template_embeddings, _model_available, _model_load_attempted
    if _model_load_attempted:
        return
    _model_load_attempted = True
    try:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer("all-MiniLM-L6-v2")
        texts = [t["text"] for t in RISKY_CLAUSE_TEMPLATES]
        _template_embeddings = _model.encode(texts, convert_to_tensor=True)
        _model_available = True
    except Exception:
        _model_available = False


def _keyword_flags(text: str) -> list[RiskFlag]:
    flags: list[RiskFlag] = []
    lower = text.lower()

    for keyword in RISK_KEYWORDS["high"]:
        if keyword in lower:
            flags.append(RiskFlag(
                category="Risk Keyword",
                severity="high",
                reason=f"Contains high-risk term: '{keyword}'",
            ))

    for keyword in RISK_KEYWORDS["medium"]:
        if keyword in lower:
            flags.append(RiskFlag(
                category="Risk Keyword",
                severity="medium",
                reason=f"Contains caution term: '{keyword}'",
            ))

    return flags


def _similarity_flags(text: str, threshold: float = 0.55) -> list[RiskFlag]:
    flags: list[RiskFlag] = []
    _try_load_model()
    if not _model_available or _model is None or _template_embeddings is None:
        return flags

    from sentence_transformers import util

    clause_emb = _model.encode(text, convert_to_tensor=True)
    scores = util.cos_sim(clause_emb, _template_embeddings)[0]

    for i, score in enumerate(scores):
        if score >= threshold:
            template = RISKY_CLAUSE_TEMPLATES[i]
            flags.append(RiskFlag(
                category=template["category"],
                severity=template["severity"],
                reason=f"Similar to known risky clause ({score:.0%} match)",
                matched_template=template["text"],
            ))

    return flags


def _compute_severity(flags: list[RiskFlag]) -> str:
    if any(f.severity == "high" for f in flags):
        return "high"
    if any(f.severity == "medium" for f in flags):
        return "medium"
    return "low"


def _compute_score(flags: list[RiskFlag]) -> float:
    score = 0.0
    for f in flags:
        if f.severity == "high":
            score += 0.35
        elif f.severity == "medium":
            score += 0.15
    return min(score, 1.0)


def score_clause(text: str) -> ClauseRisk:
    flags = _keyword_flags(text) + _similarity_flags(text)
    severity = _compute_severity(flags)
    score = _compute_score(flags)
    return ClauseRisk(score=score, severity=severity, flags=flags)
