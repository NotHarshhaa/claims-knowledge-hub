"""Readable wording for stored codes."""

_LABELS = {
    "front_end_damage": "front-end damage",
    "rear_end_damage": "rear-end damage",
    "side_impact_damage": "side-impact damage",
    "rear_end_collision": "rear-end collision",
    "lane_change_collision": "lane-change collision",
    "fire_smoke_damage": "fire and smoke damage",
    "insured_at_fault": "insured at fault",
    "third_party_at_fault": "third party at fault",
    "racing": "racing or speed contests",
    "commercial_delivery_use": "paid delivery use",
    "commercial_delivery": "paid delivery",
    "paid_with_subrogation": "paid, costs recovered",
    "paid_partial": "partly paid",
    "unknown": "not known",
}


def label(code: str) -> str:
    return _LABELS.get(code, code.replace("_", " "))


def join(items: list[str]) -> str:
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def with_article(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def capitalize(text: str) -> str:
    return text[:1].upper() + text[1:]
