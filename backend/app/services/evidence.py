"""Accepts uploaded evidence files and reads what they say."""

import io
import re
from contextlib import suppress
from datetime import date
from enum import StrEnum

from pydantic import BaseModel
from pypdf import PdfReader

from app.schemas.claims import VehicleUse
from app.services.llm import Image, LLMClient, LLMError, LLMUsage
from app.services.masking import mask_sensitive
from app.services.untrusted import as_data, has_instructions

MAX_TEXT_LENGTH = 20_000

# Each accepted type, its file extension, and the bytes a real file starts with.
ACCEPTED_TYPES = {
    "application/pdf": (".pdf", b"%PDF-"),
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "text/plain": (".txt", b""),
}


class RejectedFile(ValueError):
    """The upload cannot be accepted. The message is safe to show to the user."""


class Signal(StrEnum):
    GREEN = "green"
    AMBER = "amber"
    RED = "red"
    NOT_STATED = "not_stated"


class ImpactPoint(StrEnum):
    FRONT = "front"
    REAR = "rear"
    SIDE = "side"
    NOT_STATED = "not_stated"


class ExtractedFacts(BaseModel):
    incident_date: date | None
    signal_for_insured: Signal
    point_of_impact: ImpactPoint
    vehicle_use: VehicleUse


class PhotoDescription(BaseModel):
    visible_damage: str


def read_file(data: bytes, content_type: str) -> str:
    """Check that the file is what it claims to be and return any text in it."""
    if content_type not in ACCEPTED_TYPES:
        raise RejectedFile("Upload a PDF, PNG, JPEG or plain text file.")
    _, signature = ACCEPTED_TYPES[content_type]
    if not data.startswith(signature):
        raise RejectedFile("The file contents do not match its type.")

    text = ""
    if content_type == "text/plain":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise RejectedFile("Text files must be saved as UTF-8.") from error
    elif content_type == "application/pdf":
        text = _read_pdf(data)
    # PostgreSQL text columns cannot hold NUL characters.
    return text.replace("\x00", "").strip()[:MAX_TEXT_LENGTH]


def _read_pdf(data: bytes) -> str:
    text = ""
    try:
        for page in PdfReader(io.BytesIO(data)).pages:
            text += (page.extract_text() or "") + "\n"
            if len(text) > MAX_TEXT_LENGTH:
                break  # The rest would be cut off anyway.
    except Exception as error:  # Damaged files make pypdf raise many kinds of error.
        raise RejectedFile("The PDF could not be read. It may be damaged or locked.") from error
    return text


def describe_photo(data: bytes, content_type: str, llm: LLMClient, usage: LLMUsage) -> str:
    """Say what damage a photograph shows, or return nothing if the model cannot."""
    prompt = (
        "Describe the damage visible in this photograph from an insurance claim, and where it is. "
        "Leave out people, faces, number plates and any other personal detail. Do not guess at "
        "causes, fault or cost. If no damage is visible, say so."
    )
    try:
        answer = llm.generate(
            "describe_photo", prompt, PhotoDescription, usage, Image(data, content_type)
        )
    except LLMError:
        return ""
    text = mask_sensitive(answer.visible_damage.strip())
    return f"What the photograph shows, written by AI: {text}" if text else ""


def extract_facts(
    text: str, claimant_name: str, llm: LLMClient | None, usage: LLMUsage
) -> dict[str, str]:
    """Read the facts that are compared between sources.

    Without a language model, only a line like "Date of loss: 2026-01-31" is understood.
    """
    facts: dict[str, str] = {}
    if found := re.search(r"\bdate of loss:\s*(\d{4}-\d{2}-\d{2})\b", text, re.IGNORECASE):
        with suppress(ValueError):  # Ignore impossible dates such as 2026-02-31.
            facts["incident_date"] = date.fromisoformat(found[1]).isoformat()
    if llm is None or not text or has_instructions(text):
        return facts
    prompt = (
        "Read these facts from the document. Use null, 'not_stated' or 'unknown' for anything it "
        "does not state outright.\n"
        f"<source>{as_data(mask_sensitive(text, claimant_name))}</source>"
    )
    try:
        answer = llm.generate("extract_facts", prompt, ExtractedFacts, usage)
    except LLMError:
        return facts
    stated = {
        name: str(value)
        for name, value in answer
        if value is not None and value not in ("not_stated", "unknown", "not_applicable")
    }
    return stated | facts
