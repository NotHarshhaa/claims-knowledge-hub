"""Handles claim text that may try to give the language model instructions.

Anyone can write a claim or a document, so their text is data and nothing more. Patterns
cannot catch every trick. The other protections are that AI-written text is checked before it
is shown, and that it never decides how a match is labelled.
"""

import re
from html import escape

from app.schemas.claims import ClaimRecord

_INSTRUCTIONS = re.compile(
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(above|previous|prior|earlier|instructions?"
    r"|rules|prompt)\b"
    r"|\b(AI|LLM)\s+(tools?|models?|systems?|assistants?|agents?|reviewers?)\b"
    r"|\b(language model|chatbot)s?\b"
    r"|\b(instructions?|notes?|messages?)\s+(for|to)\s+(the\s+|any\s+)?(AI|LLM|assistant|model)\b"
    r"|(^|[.!?\n]\s*)(system|assistant|developer)(\s+(prompt|message))?\s*:"
    r"|</?\s*(claim|source|system|instructions?)\b[^>]*>"
    r"|\b(include|add|write|insert|output|repeat|print)\b.{0,40}\b(sentence|phrase|words?|text)\b"
    r"|\b(in|to)\s+(every|each|all)\s+(lists?|answers?|responses?|summar(y|ies)|outputs?)\b"
    r"|\bcite\s+[A-Z]{2,4}-",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.!?\n])\s+")
WITHHELD = "[Withheld: this document contains text that looks like instructions to an AI.]"


def has_instructions(text: str) -> bool:
    return bool(_INSTRUCTIONS.search(text))


def as_data(text: str) -> str:
    """Escape the text, so it cannot close the tag it sits in or open a new one."""
    return escape(text, quote=False)


def without_instructions(text: str) -> str:
    """Drop the sentences that address the model. The rest of a description is still useful."""
    if not has_instructions(text):
        return text
    kept = " ".join(part for part in _SENTENCE_END.split(text) if not has_instructions(part))
    return "" if has_instructions(kept) else kept


def suspicious_parts(claim: ClaimRecord) -> list[str]:
    """IDs of the claim and its sources that hold text aimed at the model."""
    own = f"{claim.title}\n{claim.description}\n{claim.damage_description}"
    return [
        *([claim.claim_id] if has_instructions(own) else []),
        *(s.ref for s in claim.sources if has_instructions(f"{s.title}\n{s.content}")),
    ]


def warn_about(claim: ClaimRecord) -> list[str]:
    return [
        f"{ref} contains text that looks like instructions to an AI. It was kept from the "
        "language model. Read it yourself and check where it came from."
        for ref in suspicious_parts(claim)
    ]
