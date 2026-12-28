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


# Words that appear in name fields but do not identify anyone.
_NOT_NAMES = set(
    "mr mrs ms miss mx dr prof sir jr sr the and of van de la claimant insured name withheld "
    "unknown test person ltd llc inc co company".split()
)


def _mask_name(text: str, name: str) -> str:
    """Mask the full name in any case, then each part of it where it is written as a name.

    Parts must be capitalized in the text, so a claimant called Mark does not hide "a mark".
    """
    name = re.sub(r"\(.*?\)", " ", name).strip()
    if len(name) > 2:
        text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "[name]", text, flags=re.IGNORECASE)
    parts = {part for word in re.split(r"[\s,]+", name) for part in (word, *word.split("-"))}
    for part in sorted(parts, key=len, reverse=True):
        part = part.strip(".'")
        if len(part) < 2 or part.lower() in _NOT_NAMES:
            continue
        forms = {part[0].upper() + part[1:], part.capitalize(), part.upper()}
        pattern = "|".join(re.escape(form) for form in sorted(forms))
        text = re.sub(rf"(?<!\w)(?:{pattern})(?!\w)", "[name]", text)
    return text


def mask_sensitive(text: str, *names: str) -> str:
    """Mask identifiers in `text`, plus any of the given personal names."""
    for name in names:
        text = _mask_name(text, name)
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def mask_policy_number(policy_number: str) -> str:
    return "•••• " + policy_number[-3:]
