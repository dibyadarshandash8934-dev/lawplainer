"""Named entity extraction for legal documents."""

import re
from dataclasses import dataclass, field

import spacy
from spacy.language import Language

from lawplain.patterns import ENTITY_RULER_PATTERNS


@dataclass
class Entity:
    text: str
    label: str
    start: int
    end: int


@dataclass
class EntitySummary:
    parties: list[str] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)
    obligations: list[str] = field(default_factory=list)
    penalties: list[str] = field(default_factory=list)
    amounts: list[str] = field(default_factory=list)
    all_entities: list[Entity] = field(default_factory=list)


_nlp: Language | None = None

DATE_PATTERN = re.compile(
    r"\b(?:"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s+\d{4}"
    r"|(?:\d{1,2}\s+(?:days?|months?|years?|weeks?))"
    r")\b",
    re.IGNORECASE,
)

AMOUNT_PATTERN = re.compile(
    r"\$[\d,]+(?:\.\d{2})?"
    r"|(?:\d+(?:\.\d+)?)\s*(?:percent|%)"
    r"|USD\s*[\d,]+",
    re.IGNORECASE,
)


def get_nlp() -> Language:
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            from spacy.cli import download
            download("en_core_web_sm")
            _nlp = spacy.load("en_core_web_sm")

        ruler = _nlp.add_pipe("entity_ruler", before="ner")
        ruler.add_patterns(ENTITY_RULER_PATTERNS)
    return _nlp


def extract_entities_from_text(text: str) -> list[Entity]:
    nlp = get_nlp()
    doc = nlp(text)
    entities: list[Entity] = []

    for ent in doc.ents:
        label = ent.label_
        if ent.label_ in ("PERSON", "ORG"):
            label = "PARTY"
        entities.append(Entity(text=ent.text, label=label, start=ent.start_char, end=ent.end_char))

    for match in DATE_PATTERN.finditer(text):
        entities.append(Entity(text=match.group(), label="DATE", start=match.start(), end=match.end()))

    for match in AMOUNT_PATTERN.finditer(text):
        entities.append(Entity(text=match.group(), label="AMOUNT", start=match.start(), end=match.end()))

    seen = set()
    unique: list[Entity] = []
    for e in entities:
        key = (e.text.lower(), e.label)
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return unique


def summarize_entities(text: str) -> EntitySummary:
    entities = extract_entities_from_text(text)
    summary = EntitySummary(all_entities=entities)

    for e in entities:
        if e.label in ("PARTY", "PERSON", "ORG"):
            if e.text not in summary.parties:
                summary.parties.append(e.text)
        elif e.label == "DATE":
            if e.text not in summary.dates:
                summary.dates.append(e.text)
        elif e.label == "OBLIGATION":
            snippet = text[max(0, e.start - 20):min(len(text), e.end + 80)].strip()
            summary.obligations.append(snippet)
        elif e.label == "PENALTY":
            snippet = text[max(0, e.start - 20):min(len(text), e.end + 80)].strip()
            summary.penalties.append(snippet)
        elif e.label == "AMOUNT":
            if e.text not in summary.amounts:
                summary.amounts.append(e.text)

    obligation_pattern = re.compile(
        r"(?:[Tt]he\s+\w+\s+)?(?:shall|must|agrees?\s+to|is\s+required\s+to)\s+[^.]{10,120}\.",
        re.IGNORECASE,
    )
    for match in obligation_pattern.finditer(text):
        snippet = match.group().strip()
        if snippet not in summary.obligations:
            summary.obligations.append(snippet)

    penalty_pattern = re.compile(
        r"[^.]*(?:forfeit|penalty|liquidated\s+damages|late\s+fee|termination\s+fee)[^.]*\.",
        re.IGNORECASE,
    )
    for match in penalty_pattern.finditer(text):
        snippet = match.group().strip()
        if snippet not in summary.penalties:
            summary.penalties.append(snippet)

    return summary
