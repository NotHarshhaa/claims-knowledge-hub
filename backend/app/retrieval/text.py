import re

_STOPWORDS = frozenset(
    """
    a an and are as at be been both but by for from had has have in into is it its of on or
    over said say says that the their them then there they this to was were when which while
    with not no after before during under
    """.split()
)


def tokenize(text: str) -> list[str]:
    """Lowercase words without stopwords or simple plural endings."""
    tokens = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in _STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        tokens.append(word)
    return tokens
