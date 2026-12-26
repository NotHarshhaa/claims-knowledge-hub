import io

import pytest
from pydantic import ValidationError
from pypdf import PdfWriter

from app.core.config import Settings
from app.core.security import LoginThrottle
from app.models import User
from app.services.evidence import extract_facts
from app.services.llm import LLMUsage
from app.services.storage import LocalStorage

API = "/api/v1"
NEW_CLAIM = {
    "title": "Collision at a crossroads",
    "line_of_business": "auto",
    "region": "west",
    "claimant_name": "Test Person (fictional)",
    "policy_number": "PA-0005555",
    "asset": "2020 test sedan",
    "location": "Test St",
    "incident_date": "2026-12-01",
    "reported_date": "2026-12-02",
    "description": "Another car turned left across the insured at an intersection. They collided.",
    "damage_description": "Front bumper and hood damaged. The car was towed.",
}


@pytest.fixture
def claim_id(client, sign_in):
    response = client.post(f"{API}/claims", json=NEW_CLAIM, headers=sign_in("adjuster"))
    assert response.status_code == 201, response.text
    return response.json()["claim_id"]


def upload(client, headers, claim_id, data, content_type="text/plain", **fields):
    form = {"title": "Report", "evidence_type": "incident_report", **fields}
    files = {"file": ("upload.bin", data, content_type)}
    return client.post(f"{API}/claims/{claim_id}/evidence", data=form, files=files, headers=headers)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").json() == {"status": "ready"}


@pytest.mark.parametrize(
    "path", ["/claims", "/claims/NEW-001", "/sources/IN-101", "/audit", "/auth/me", "/analyses/x"]
)
def test_every_endpoint_needs_a_sign_in(client, path):
    assert client.get(API + path).status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get(API + path, headers=bad).status_code == 401


def test_wrong_password_and_unknown_user_look_the_same(client):
    answers = [
        client.post(f"{API}/auth/login", data={"username": name, "password": "wrong"})
        for name in ("admin@example.test", "nobody@example.test")
    ]
    assert [answer.status_code for answer in answers] == [401, 401]
    assert answers[0].json() == answers[1].json()


def test_login_throttle():
    throttle = LoginThrottle(max_failures=2)
    throttle.record_failure("a")
    assert not throttle.is_blocked("a")
    throttle.record_failure("a")
    assert throttle.is_blocked("a")
    assert not throttle.is_blocked("b")
    throttle.reset("a")
    assert not throttle.is_blocked("a")


def test_deactivated_users_lose_access_at_once(client, sign_in, session):
    headers = sign_in("admin")
    user = session.get(User, "admin@example.test")
    user.is_active = False
    session.commit()
    try:
        assert client.get(f"{API}/auth/me", headers=headers).status_code == 401
    finally:
        user.is_active = True
        session.commit()


def test_restricted_claims_are_hidden_from_adjusters(client, sign_in):
    adjuster, supervisor = sign_in("adjuster"), sign_in("supervisor")

    def listed(headers):
        answer = client.get(f"{API}/claims", params={"kind": "historical"}, headers=headers)
        return {claim["claim_id"] for claim in answer.json()}

    assert listed(supervisor) - listed(adjuster) == {"HC-107"}
    for path in ("claims/HC-107", "sources/IN-107", "sources/IN-107/file"):
        assert client.get(f"{API}/{path}", headers=adjuster).status_code == 404
    assert client.get(f"{API}/claims/HC-107", headers=supervisor).status_code == 200

    denied = client.get(f"{API}/audit", params={"denied_only": True}, headers=supervisor).json()
    assert {"HC-107", "IN-107"} <= {event["resource"] for event in denied}


def test_personal_details_on_past_claims_are_masked_for_adjusters(client, sign_in):
    path = f"{API}/claims/HC-101"
    masked = client.get(path, headers=sign_in("adjuster")).json()
    assert masked["claimant_name"] == "Withheld"
    assert masked["policy_number"] == "•••• 101"
    full = client.get(path, headers=sign_in("supervisor")).json()
    assert full["claimant_name"].startswith("Marisol")


def test_only_supervisors_read_the_audit_log(client, sign_in):
    assert client.get(f"{API}/audit", headers=sign_in("adjuster")).status_code == 403
    assert client.get(f"{API}/audit", headers=sign_in("supervisor")).status_code == 200


def test_analysis_and_review(client, sign_in):
    headers = sign_in("adjuster")
    answer = client.post(f"{API}/claims/NEW-001/analyses", headers=headers)
    assert answer.status_code == 201, answer.text
    run = answer.json()
    assert run["result"]["retrieval_status"] == "matches_found"
    assert run["review_decision"] is None
    assert "HC-107" not in answer.text

    review = {"decision": "accepted", "notes": "Footage requested."}
    path = f"{API}/analyses/{run['id']}/review"
    reviewed = client.post(path, json=review, headers=headers).json()
    assert reviewed["review_decision"] == "accepted"
    assert reviewed["reviewed_by"] == "adjuster@example.test"
    assert client.post(path, json={"decision": "approve"}, headers=headers).status_code == 422


def test_an_analysis_naming_hidden_claims_is_hidden_too(client, sign_in):
    adjuster, supervisor = sign_in("adjuster"), sign_in("supervisor")
    own = client.post(f"{API}/claims/NEW-001/analyses", headers=adjuster).json()
    other = client.post(f"{API}/claims/NEW-001/analyses", headers=supervisor).json()
    assert client.get(f"{API}/analyses/{other['id']}", headers=adjuster).status_code == 404
    assert client.get(f"{API}/analyses/{own['id']}", headers=supervisor).status_code == 200
    claim = client.get(f"{API}/claims/NEW-001", headers=adjuster).json()
    assert claim["latest_analysis_id"] == own["id"]


def test_resolved_claims_cannot_be_analyzed_or_changed(client, sign_in):
    headers = sign_in("adjuster")
    assert client.post(f"{API}/claims/HC-101/analyses", headers=headers).status_code == 409
    assert upload(client, headers, "HC-101", b"text").status_code == 409


def test_a_claim_from_free_text_finds_its_matches(client, sign_in, claim_id):
    answer = client.post(f"{API}/claims/{claim_id}/analyses", headers=sign_in("adjuster"))
    result = answer.json()["result"]
    assert result["attribute_origins"]["incident_context"] == "extracted"
    assert "HC-101" in {match["claim_id"] for match in result["historical_matches"]}


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({"region": "east"}, 403),
        ({"sensitivity": "restricted"}, 403),
        ({"reported_date": "2026-11-30"}, 422),
        ({"title": "   "}, 422),
        ({"line_of_business": "aviation"}, 422),
    ],
)
def test_invalid_claims_are_refused(client, sign_in, change, status):
    answer = client.post(f"{API}/claims", json=NEW_CLAIM | change, headers=sign_in("adjuster"))
    assert answer.status_code == status


def test_uploaded_evidence_is_compared_with_the_claim(client, sign_in, claim_id):
    headers = sign_in("adjuster")
    text = b"Date of loss: 2026-11-28. Two vehicles collided."
    uploaded = upload(client, headers, claim_id, text)
    assert uploaded.status_code == 201, uploaded.text
    ref = uploaded.json()["ref"]

    source = client.get(f"{API}/sources/{ref}", headers=headers).json()
    assert source["has_file"] is True
    download = client.get(f"{API}/sources/{ref}/file", headers=headers)
    assert download.content == text
    assert download.headers["content-disposition"].startswith("attachment")

    result = client.post(f"{API}/claims/{claim_id}/analyses", headers=headers).json()["result"]
    conflict = next(c for c in result["contradictions"] if c["claim_id"] == claim_id)
    assert conflict["values"] == {"2026-12-01": [claim_id], "2026-11-28": [ref]}
    assert result["recommendations"][0]["basis"] == "contradiction"


def test_uploads_are_checked(client, sign_in, claim_id):
    headers = sign_in("adjuster")
    assert upload(client, headers, claim_id, b"<html>", "text/html").status_code == 422
    assert upload(client, headers, claim_id, b"not a png", "image/png").status_code == 422
    assert upload(client, headers, claim_id, b"%PDF-broken", "application/pdf").status_code == 422
    too_large = b"a" * (10 * 1024 * 1024 + 1)
    assert upload(client, headers, claim_id, too_large).status_code == 413

    buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    writer.write(buffer)
    accepted = upload(client, headers, claim_id, buffer.getvalue(), "application/pdf")
    assert accepted.status_code == 201


def test_impossible_dates_in_documents_are_ignored():
    assert extract_facts("Date of loss: 2026-02-31", "", None, LLMUsage()) == {}


def test_storage_refuses_paths_outside_its_folder(tmp_path):
    with pytest.raises(ValueError):
        LocalStorage(tmp_path / "files").put("../escape.txt", b"", "text/plain")


@pytest.mark.parametrize(
    "values",
    [
        {"app_env": "production"},
        {"app_env": "production", "jwt_secret": "x" * 40, "seed_demo_data": True},
        {"llm_provider": "gemini"},
        {"reranker": "llm"},
        {"storage_backend": "s3"},
    ],
)
def test_unsafe_or_incomplete_settings_are_refused(values):
    defaults = {"seed_demo_data": False, "gemini_api_key": None, "s3_bucket": None}
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **(defaults | values))
