"""Removes personal identifiers from text before it leaves the platform."""

import re

_PATTERNS = [
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[email]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[national id]"),
    (re.compile(r"\b(?=\w*\d)(?=\w*[A-Z])[A-HJ-NPR-Z0-9]{17}\b"), "[vin]"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[card number]"),
    (re.compile(r"(?<!\w)(?:\+?\d{1,3}[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"), "[phone]"),
    (re.compile(r"\b[A-Z]{2}-\d{7}\b"), "[policy number]"),
]


def mask_sensitive(text: str, *names: str) -> str:
    """Mask identifiers in `text`, plus any of the given personal names."""
    for name in names:
        name = name.removesuffix("(fictional)").strip()
        if len(name) > 2:
            text = re.sub(re.escape(name), "[name]", text, flags=re.IGNORECASE)
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def mask_policy_number(policy_number: str) -> str:
    return "•••• " + policy_number[-3:]
