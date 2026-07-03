"""Document ingestion and clause segmentation."""

import re
from dataclasses import dataclass, field
from io import BytesIO

from pdfminer.high_level import extract_text


@dataclass
class Clause:
    index: int
    text: str
    heading: str = ""


@dataclass
class Document:
    raw_text: str
    clauses: list[Clause] = field(default_factory=list)
    source: str = "text"


def extract_from_pdf(file_bytes: bytes) -> str:
    return extract_text(BytesIO(file_bytes)) or ""


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_into_clauses(text: str) -> list[Clause]:
    text = clean_text(text)
    if not text:
        return []

    # Numbered sections: "1.", "1.1", "Section 1", "ARTICLE I"
    section_pattern = re.compile(
        r"(?m)^(?:"
        r"(?:Section|ARTICLE|Article|Clause)\s+[\dIVXLC]+[\.\:]?\s*[^\n]*"
        r"|"
        r"\d+(?:\.\d+)*\.?\s+[A-Z][^\n]{0,120}"
        r")"
    )

    splits = list(section_pattern.finditer(text))
    clauses: list[Clause] = []

    if not splits:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for i, para in enumerate(paragraphs):
            clauses.append(Clause(index=i + 1, text=para))
        return clauses

    if splits[0].start() > 0:
        preamble = text[:splits[0].start()].strip()
        if preamble:
            clauses.append(Clause(index=1, text=preamble, heading="Preamble"))

    for i, match in enumerate(splits):
        start = match.start()
        end = splits[i + 1].start() if i + 1 < len(splits) else len(text)
        block = text[start:end].strip()
        lines = block.split("\n", 1)
        heading = lines[0].strip()
        body = lines[1].strip() if len(lines) > 1 else block
        full_text = body if body else heading
        clauses.append(Clause(index=len(clauses) + 1, text=full_text, heading=heading))

    return clauses


def parse_document(text: str, source: str = "text") -> Document:
    cleaned = clean_text(text)
    clauses = split_into_clauses(cleaned)
    return Document(raw_text=cleaned, clauses=clauses, source=source)


def parse_pdf(file_bytes: bytes) -> Document:
    text = extract_from_pdf(file_bytes)
    return parse_document(text, source="pdf")
