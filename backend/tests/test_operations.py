import json
import logging
import socketserver
import struct
import threading
from datetime import timedelta

import pytest
from sqlalchemy.exc import OperationalError

from app.agents.evidence_validator import citable_text, invents_details
from app.api import claims as claims_api
from app.core.access import AccessScope
from app.core.config import get_settings
from app.core.observability import JsonFormatter
from app.main import app
from app.models import AnalysisRun, Source
from app.models.tables import utcnow
from app.services import insights
from app.services.evidence import PhotoDescription, describe_photo
from app.services.llm import LLMError, LLMUsage
from app.services.retention import Expired, delete_expired, find_expired
from app.services.storage import get_storage
from tests.helpers import API, upload

EICAR = rb"X5O!P%@AP[4\PZX54(P^)7CC)7}" + b"$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def test_every_answer_has_an_id_and_safe_headers(client):
    first, second = client.get("/health"), client.get("/health")
    assert first.headers["x-request-id"] != second.headers["x-request-id"]
    assert first.headers["x-content-type-options"] == "nosniff"
    assert first.headers["cache-control"] == "no-store"


def test_unexpected_errors_are_logged_but_not_shown(client, sign_in, monkeypatch, caplog):
    def fail(*args):
        raise RuntimeError("secret internals")

    monkeypatch.setattr(claims_api, "search_claims", fail)
    answer = client.get(f"{API}/claims", headers=sign_in("adjuster"))
    assert answer.status_code == 500
    assert "secret internals" not in answer.text
    assert answer.headers["x-request-id"] in answer.json()["detail"]
    assert "secret internals" in caplog.text


def test_a_database_outage_is_reported_as_temporary(client, sign_in, monkeypatch):
    def fail(*args):
        raise OperationalError("SELECT", {}, Exception("connection refused"))

    monkeypatch.setattr(claims_api, "search_claims", fail)
    answer = client.get(f"{API}/claims", headers=sign_in("adjuster"))
    assert answer.status_code == 503
    assert answer.headers["retry-after"] == "5"


def test_oversized_requests_are_refused(client, sign_in):
    size = (get_settings().max_upload_mb + 1) * 1024 * 1024 + 1
    headers = sign_in("adjuster")
    assert client.post(f"{API}/claims", content=b"a" * size, headers=headers).status_code == 413
    # Without a declared size, the request is counted while it arrives.
    parts = (b"a" * 1024 * 1024 for _ in range(size // (1024 * 1024) + 1))
    assert client.post(f"{API}/claims", content=parts, headers=headers).status_code == 413


def test_searches_are_not_written_to_the_log(client, sign_in, caplog):
    caplog.set_level(logging.INFO)
    client.get(f"{API}/claims", params={"q": "Marisol"}, headers=sign_in("adjuster"))
    assert f"GET {API}/claims 200" in caplog.text
    assert "Marisol" not in "".join(
        record.getMessage() for record in caplog.records if record.name == "request"
    )


def test_json_logs():
    record = logging.LogRecord("app", logging.INFO, "", 0, "Hello %s", ("there",), None)
    record.request_id = "abc"
    entry = json.loads(JsonFormatter().format(record))
    assert (entry["message"], entry["request"]) == ("Hello there", "abc")


def test_audit_log_can_be_filtered_and_downloaded(client, sign_in, claim_id):
    supervisor = sign_in("supervisor")

    def read(**params):
        return client.get(f"{API}/audit", params=params, headers=supervisor).json()

    created = read(action="claim.create", resource=claim_id)
    assert created["total"] == 1
    assert created["items"][0]["actor"] == "adjuster@example.test"
    day = created["items"][0]["at"][:10]
    assert read(resource=claim_id, since=day, until=day)["total"] == 1
    assert read(resource=claim_id, until="2020-01-01")["total"] == 0
    assert read(actor="supervisor", action="claim.create", resource=claim_id)["total"] == 0
    assert len(read(limit=2)["items"]) == 2

    client.post(f"{API}/auth/login", data={"username": "=cmd|calc", "password": "x"})
    path = f"{API}/audit/export"
    assert client.get(path, headers=sign_in("adjuster")).status_code == 403
    file = client.get(path, params={"denied_only": True}, headers=supervisor)
    assert file.headers["content-type"].startswith("text/csv")
    # A spreadsheet must show this as text, not run it.
    assert ",'=cmd|calc," in file.text


def test_insights_add_up(client, sign_in, claim_id):
    supervisor = sign_in("supervisor")

    def read():
        return client.get(f"{API}/insights", params={"days": 7}, headers=supervisor).json()

    before = read()
    run = client.post(f"{API}/claims/{claim_id}/analyses", headers=sign_in("adjuster")).json()
    after = read()
    assert after["analyses"] == before["analyses"] + 1
    assert after["awaiting_review"] == before["awaiting_review"] + 1
    assert len(after["per_day"]) == 7
    assert after["per_day"][-1]["analyses"] == after["analyses"]
    assert after["median_ms"] > 0
    review = {"decision": "accepted"}
    client.post(f"{API}/analyses/{run['id']}/review", json=review, headers=supervisor)
    assert read()["awaiting_review"] == before["awaiting_review"]
    assert client.get(f"{API}/insights", headers=sign_in("adjuster")).status_code == 403


def test_insights_without_any_analyses(session, monkeypatch):
    monkeypatch.setattr(insights, "utcnow", lambda: utcnow() + timedelta(days=60))
    scope = AccessScope("x", "admin", frozenset({"west"}))
    empty = insights.summarize_usage(session, scope, 7)
    assert (empty.analyses, empty.median_ms, empty.slowest_ms) == (0, None, None)


class FakeScanner(socketserver.StreamRequestHandler):
    """Speaks the part of the ClamAV protocol that uploads use."""

    def handle(self):
        assert self.rfile.read(10) == b"zINSTREAM\0"
        data = b""
        while size := struct.unpack("!I", self.rfile.read(4))[0]:
            data += self.rfile.read(size)
        found = b"Eicar-Signature FOUND" if EICAR in data else b"OK"
        self.wfile.write(b"stream: " + found + b"\0")


def test_uploads_are_scanned_when_a_scanner_is_set(client, sign_in, claim_id, monkeypatch):
    headers = sign_in("adjuster")
    settings = get_settings()
    with socketserver.TCPServer(("127.0.0.1", 0), FakeScanner) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setattr(settings, "clamav_host", "127.0.0.1")
        monkeypatch.setattr(settings, "clamav_port", server.server_address[1])
        assert upload(client, headers, claim_id, b"Clean text" * 20_000).status_code == 201
        infected = upload(client, headers, claim_id, EICAR)
        assert infected.status_code == 422
        assert "malware" in infected.json()["detail"]
        server.shutdown()
    # With the scanner gone, nothing is accepted unchecked.
    assert upload(client, headers, claim_id, b"Other text").status_code == 503


def test_photographs_are_described_only_when_allowed(client, sign_in, claim_id, monkeypatch):
    class Model:
        def generate(self, task, prompt, schema, usage, image=None):
            if schema is not PhotoDescription:
                raise LLMError("Not needed here")
            assert image.data.startswith(PNG)
            return PhotoDescription(visible_damage="Front bumper crushed. Call 555-010-1234.")

    headers = sign_in("adjuster")
    monkeypatch.setattr(claims_api, "get_llm", Model)

    def content(data):
        ref = upload(client, headers, claim_id, data, "image/png").json()["ref"]
        return client.get(f"{API}/sources/{ref}", headers=headers).json()["content"]

    assert content(PNG + b"1") == ""
    monkeypatch.setattr(get_settings(), "read_photos", True)
    text = content(PNG + b"2")
    assert "written by AI: Front bumper crushed." in text
    assert "555-010-1234" not in text


def test_a_failed_photo_description_does_not_stop_the_upload():
    class Failing:
        def generate(self, *args):
            raise LLMError("The language model request failed.")

    assert describe_photo(PNG, "image/png", Failing(), LLMUsage()) == ""


@pytest.mark.parametrize(
    ("text", "invented"),
    [
        ("The loss was on 12 August 2025.", False),
        ("The loss was on 13 August 2025.", True),
        ("HC-104 had conflicting reports.", False),
        ("HC-999 had conflicting reports.", True),
        ("Repairs cost $48,250.", True),
        ("Both drivers entered the junction.", False),
    ],
)
def test_invented_details_are_noticed(claims, text, invented):
    evidence = citable_text(claims["HC-104"])
    assert invents_details(text, ["HC-104"], evidence) is invented


def test_interactive_documentation_lists_every_endpoint(client):
    schema = client.get("/openapi.json").json()
    assert len(schema["paths"]) >= 20
    assert app.title in client.get("/docs").text


def test_only_expired_records_are_deleted(client, sign_in, session, claim_id):
    headers = sign_in("adjuster")
    old, kept = (
        upload(client, headers, claim_id, text).json()["ref"] for text in (b"Old", b"Kept")
    )
    run = client.post(f"{API}/claims/{claim_id}/analyses", headers=headers).json()["id"]
    client.post(f"{API}/sources/{old}/withdraw", headers=headers)
    source = session.get(Source, old)
    source.withdrawn_at = utcnow() - timedelta(days=100)
    session.commit()
    key = source.storage_key

    expired = find_expired(session, analysis_days=90, withdrawn_days=90, audit_days=90)
    assert (expired.analyses, expired.documents, expired.audit_events) == ([], [old], [])
    delete_expired(session, expired, get_storage())
    session.expunge_all()
    assert session.get(Source, old) is None
    assert session.get(Source, kept) is not None
    assert session.get(AnalysisRun, run) is not None
    with pytest.raises(FileNotFoundError):
        get_storage().get(key)

    assert find_expired(session) == Expired([], [], [])
