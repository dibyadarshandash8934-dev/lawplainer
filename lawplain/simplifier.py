"""Plain-language rewriting of legal text."""

import re

from lawplain.patterns import LEGAL_JARGON


def replace_jargon(text: str) -> str:
    result = text
    for jargon, plain in sorted(LEGAL_JARGON.items(), key=lambda x: -len(x[0])):
        pattern = re.compile(re.escape(jargon), re.IGNORECASE)
        result = pattern.sub(plain, result)
    return result


def simplify_obligations(text: str) -> str:
    replacements = [
        (r"\bshall not\b", "must not"),
        (r"\bshall\b", "must"),
        (r"\bagrees to\b", "agrees to"),
        (r"\bis required to\b", "has to"),
        (r"\bnotwithstanding\b", "despite"),
        (r"\bpursuant to\b", "according to"),
        (r"\bherein\b", "in this document"),
        (r"\bhereof\b", "of this document"),
        (r"\bthereof\b", "of that"),
        (r"\bwhereas\b", "because"),
    ]
    result = text
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def shorten_sentences(text: str, max_words: int = 30) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    simplified: list[str] = []

    for sentence in sentences:
        words = sentence.split()
        if len(words) <= max_words:
            simplified.append(sentence)
            continue

        chunks: list[str] = []
        current: list[str] = []
        for word in words:
            current.append(word)
            if word.endswith((".", "!", "?")) and len(current) >= 10:
                chunks.append(" ".join(current))
                current = []
        if current:
            chunks.append(" ".join(current))
        simplified.extend(chunks)

    return " ".join(simplified)


def add_plain_summary(text: str) -> str:
    lower = text.lower()
    summaries: list[str] = []

    if any(w in lower for w in ["waive", "waiver"]):
        summaries.append("⚠️ This section asks you to give up a legal right.")
    if "indemnif" in lower:
        summaries.append("⚠️ You may have to pay for the other party's losses or legal costs.")
    if "arbitration" in lower:
        summaries.append("⚠️ Disputes may need to be handled outside of court.")
    if any(w in lower for w in ["forfeit", "liquidated damages", "penalty"]):
        summaries.append("⚠️ There are financial penalties described here.")
    if "automatically renew" in lower or "auto-renew" in lower:
        summaries.append("⚠️ This may renew automatically unless you cancel.")
    if "sole discretion" in lower or "modify at any time" in lower:
        summaries.append("⚠️ The other party can change terms on their own.")
    if "non-compete" in lower or "non-solicitation" in lower:
        summaries.append("⚠️ Your future work options may be restricted.")

    if "shall" in lower or "must" in lower:
        summaries.append("📋 This section describes something you must do (or must not do).")

    return "\n".join(summaries)


def simplify(text: str) -> dict:
    jargon_replaced = replace_jargon(text)
    obligations_simplified = simplify_obligations(jargon_replaced)
    plain_text = shorten_sentences(obligations_simplified)
    summary = add_plain_summary(text)

    return {
        "original": text,
        "plain": plain_text,
        "summary": summary,
    }
