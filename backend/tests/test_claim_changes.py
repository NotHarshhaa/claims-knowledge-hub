import json

import pytest
from sqlalchemy import select

from app.api import claims as claims_api
from app.models import AuditEvent, Claim, ClaimChunk
from app.services.storage import get_storage
from tests.helpers import API, NEW_CLAIM, upload

OUTCOME = {
    "outcome": "paid",
    "summary": "The other driver ran the red light. Repairs were paid in full.",
    "liability_context": "third_party_at_fault",
    "liability_finding": "Third party 100% at fault",
    "settlement_amount": 4200,
    "resolved_date": "2026-12-20",
}


def edit(client, headers, claim_id, version, **changes):
    body = NEW_CLAIM | {"version": version} | changes
    return client.put(f"{API}/claims/{claim_id}", json=body, headers=headers)


def resolve(client, headers, claim_id, **changes):
    path = f"{API}/claims/{claim_id}/resolution"
    return client.post(path, json=OUTCOME | changes, headers=headers)


def read(client, headers, claim_id):
    return client.get(f"{API}/claims/{claim_id}", headers=headers).json()


def analyze(client, headers, claim_id):
    return client.post(f"{API}/claims/{claim_id}/analyses", headers=headers).json()


def test_an_edit_is_saved_and_audited(client, sign_in, session, claim_id):
    headers = sign_in("adjuster")
    before = read(client, headers, claim_id)
    answer = edit(client, headers, claim_id, before["version"], title="Hit at a crossroads")
    assert answer.status_code == 200, answer.text
    after = answer.json()
    assert after["title"] == "Hit at a crossroads"
    assert after["version"] > before["version"]
    event = session.scalar(select(AuditEvent).where(AuditEvent.action == "claim.edit"))
    assert event.details == {"fields": ["title"]}


def test_two_people_cannot_overwrite_each_other(client, sign_in, claim_id):
    version = read(client, sign_in("adjuster"), claim_id)["version"]
    first = edit(client, sign_in("adjuster"), claim_id, version, title="First")
    second = edit(client, sign_in("supervisor"), claim_id, version, title="Second")
    assert (first.status_code, second.status_code) == (200, 409)
    assert "Someone else changed" in second.json()["detail"]
    assert read(client, sign_in("adjuster"), claim_id)["title"] == "First"


def test_an_edit_keeps_attributes_it_does_not_mention(client, sign_in, session, claim_id):
    claim = session.get(Claim, claim_id)
    claim.attributes = claim.attributes | {"evidence_available": ["dashcam_footage"]}
    session.commit()
    headers = sign_in("adjuster")
    version = read(client, headers, claim_id)["version"]
    saved = edit(client, headers, claim_id, version, attributes={"severity": "severe"}).json()
    assert saved["attributes"]["severity"] == "severe"
    assert saved["attributes"]["evidence_available"] == ["dashcam_footage"]


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({"region": "east"}, 403),
        ({"sensitivity": "restricted"}, 403),
        ({"reported_date": "2026-11-30"}, 422),
    ],
)
def test_an_edit_follows_the_same_rules_as_a_new_claim(client, sign_in, claim_id, change, status):
    headers = sign_in("adjuster")
    version = read(client, headers, claim_id)["version"]
    assert edit(client, headers, claim_id, version, **change).status_code == status


def test_notes_are_compared_with_the_claim(client, sign_in, claim_id):
    headers = sign_in("adjuster")
    run = analyze(client, headers, claim_id)
    assert run["is_outdated"] is False
    version = read(client, headers, claim_id)["version"]

    note = {"title": "Call with the driver", "content": "Date of loss: 2026-11-30, they said."}
    added = client.post(f"{API}/claims/{claim_id}/notes", json=note, headers=headers)
    assert added.status_code == 201, added.text
    ref = added.json()["ref"]
    assert added.json()["added_by"] == "adjuster@example.test"

    claim = read(client, headers, claim_id)
    assert claim["latest_analysis_is_outdated"] is True
    # Adding a note must not get in the way of someone who is editing the claim.
    assert claim["version"] == version

    conflict = analyze(client, headers, claim_id)["result"]["contradictions"]
    conflict = next(item for item in conflict if item["claim_id"] == claim_id)
    assert conflict["values"]["2026-11-30"] == [ref]
    assert client.get(f"{API}/analyses/{run['id']}", headers=headers).json()["is_outdated"] is True
    runs = client.get(f"{API}/claims/{claim_id}/analyses", headers=headers).json()
    assert len(runs) == 2
    assert runs[1]["id"] == run["id"]


def test_withdrawn_evidence_is_left_out_but_can_still_be_opened(client, sign_in, claim_id):
    headers = sign_in("adjuster")
    ref = upload(client, headers, claim_id, b"Date of loss: 2026-11-28.").json()["ref"]

    def conflicts():
        found = analyze(client, headers, claim_id)["result"]["contradictions"]
        return [item for item in found if item["claim_id"] == claim_id]

    assert conflicts()
    path = f"{API}/sources/{ref}"
    withdrawn = client.post(f"{path}/withdraw", headers=headers)
    assert withdrawn.status_code == 200, withdrawn.text
    assert client.post(f"{path}/withdraw", headers=headers).status_code == 409
    assert read(client, headers, claim_id)["sources"] == []
    assert conflicts() == []

    source = client.get(path, headers=headers).json()
    assert source["withdrawn_by"] == "adjuster@example.test"
    assert source["can_withdraw"] is False
    assert client.get(f"{path}/file", headers=headers).status_code == 200


def test_evidence_can_be_dated_and_is_only_added_once(client, sign_in, claim_id):
    headers = sign_in("adjuster")
    first = upload(client, headers, claim_id, b"Report text", dated="2026-12-03")
    assert first.json()["dated"] == "2026-12-03"
    again = upload(client, headers, claim_id, b"Report text")
    assert again.status_code == 409
    assert first.json()["ref"] in again.json()["detail"]
    assert upload(client, headers, claim_id, b"Later", dated="2099-01-01").status_code == 422
    assert upload(client, headers, claim_id, b"").status_code == 422


def test_a_failed_upload_leaves_no_file_behind(client, sign_in, claim_id, monkeypatch):
    stored = []
    storage = get_storage()
    put = storage.put
    monkeypatch.setattr(storage, "put", lambda key, *rest: (stored.append(key), put(key, *rest)))

    def fail(*args, **kwargs):
        raise RuntimeError("The database went away")

    monkeypatch.setattr(claims_api, "record_audit", fail)
    assert upload(client, sign_in("adjuster"), claim_id, b"Report text").status_code == 500
    with pytest.raises(FileNotFoundError):
        storage.get(stored[0])


def test_a_resolved_claim_teaches_the_next_one(client, sign_in, session, claim_id):
    adjuster, supervisor = sign_in("adjuster"), sign_in("supervisor")
    ref = upload(client, adjuster, claim_id, b"Footage shows the other car on red.").json()["ref"]
    step = {
        "code": "obtain_traffic_camera_footage",
        "finding": "City footage settled who had the green light.",
        "source_ref": ref,
    }
    assert resolve(client, adjuster, claim_id).status_code == 403
    done = resolve(client, supervisor, claim_id, investigation_steps=[step])
    assert done.status_code == 200, done.text
    claim = done.json()
    assert (claim["kind"], claim["outcome"]) == ("historical", "paid")
    # What the text says is saved, because matching depends on it.
    assert claim["attributes"]["incident_context"] == "intersection_collision"
    assert claim["attributes"]["liability_context"] == "third_party_at_fault"
    chunks = select(ClaimChunk).where(ClaimChunk.claim_id == claim_id)
    assert len(session.scalars(chunks).all()) == 2

    body = NEW_CLAIM | {"title": "Another crossroads collision"}
    second = client.post(f"{API}/claims", json=body, headers=adjuster).json()["claim_id"]
    result = analyze(client, adjuster, second)["result"]
    assert claim_id in {match["claim_id"] for match in result["historical_matches"]}
    assert any(ref in item["citations"] for item in result["recommendations"])

    version = claim["version"]
    assert edit(client, supervisor, claim_id, version, title="Changed").status_code == 409
    assert resolve(client, supervisor, claim_id).status_code == 409

    reopen = f"{API}/claims/{claim_id}/reopen"
    reason = {"reason": "New footage arrived."}
    assert client.post(reopen, json=reason, headers=adjuster).status_code == 403
    opened = client.post(reopen, json=reason, headers=supervisor).json()
    assert (opened["kind"], opened["resolution"]) == ("new", None)
    assert "Claim reopened" in {source["title"] for source in opened["sources"]}
    assert session.scalars(chunks).all() == []
    assert client.post(reopen, json=reason, headers=supervisor).status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"outcome": "maybe"},
        {"liability_context": "unknown"},
        {"settlement_amount": -1},
        {"resolved_date": "2026-11-01"},
        {"resolved_date": "2099-01-01"},
        {"investigation_steps": [{"code": "made_up", "finding": "x", "source_ref": "x"}]},
        {
            "investigation_steps": [
                {"code": "obtain_dashcam_footage", "finding": "x", "source_ref": "IN-101"}
            ]
        },
    ],
)
def test_outcomes_are_checked(client, sign_in, claim_id, change):
    headers = sign_in("supervisor")
    assert resolve(client, headers, claim_id, **change).status_code == 422
    assert read(client, headers, claim_id)["kind"] == "new"


def test_a_claim_stays_open_when_it_cannot_be_indexed(client, sign_in, claim_id, monkeypatch):
    class Broken:
        model = "broken"

        def embed_documents(self, texts):
            raise ConnectionError("No answer")

    monkeypatch.setattr(claims_api, "get_embedder", Broken)
    headers = sign_in("supervisor")
    assert resolve(client, headers, claim_id).status_code == 503
    assert read(client, headers, claim_id)["kind"] == "new"


def test_search_filters_and_pages(client, sign_in):
    headers = sign_in("adjuster")

    def search(role_headers=headers, **params):
        params = {"kind": "historical", **params}
        answer = client.get(f"{API}/claims", params=params, headers=role_headers)
        assert answer.status_code == 200, answer.text
        return answer.json()

    everything = search()
    assert everything["total"] == len(everything["items"])
    pages = [search(limit=3, offset=offset)["items"] for offset in (0, 3)]
    assert pages[0] + pages[1] == everything["items"][:6]
    oldest = search(sort="oldest")["items"]
    assert oldest[0]["reported_date"] == min(item["reported_date"] for item in oldest)

    found = {item["claim_id"] for item in search(q="hc-101")["items"]}
    assert found == {"HC-101"}
    assert search(q="100%")["total"] == 0  # Not treated as a wildcard.
    marine = search(line_of_business="marine")["items"]
    assert {item["line_of_business"] for item in marine} <= {"marine"}

    # The claimant's name is hidden from adjusters, so searching must not give it away.
    assert search(q="Marisol")["total"] == 0
    assert search(sign_in("supervisor"), q="Marisol")["total"] == 1


@pytest.fixture
def imported():
    source = {"ref": "IMP-NOTE-1", "source_type": "investigation_note", "title": "Note"}
    resolution = {
        "outcome": "paid",
        "summary": "Paid.",
        "liability_finding": "Third party",
        "resolved_date": "2026-01-20",
    }
    claim = NEW_CLAIM | {
        "claim_id": "IMP-1",
        "incident_date": "2026-01-01",
        "reported_date": "2026-01-02",
        "region": "east",
        "sources": [source],
        "resolution": resolution,
    }
    return claim


def import_claims(client, headers, items, **form):
    data = items if isinstance(items, bytes) else json.dumps({"claims": items}).encode()
    files = {"file": ("claims.json", data, "application/json")}
    return client.post(f"{API}/claims/import", data=form, files=files, headers=headers)


def test_import_checks_everything_before_saving(client, sign_in, session, imported):
    admin = sign_in("admin")
    assert import_claims(client, sign_in("supervisor"), [imported]).status_code == 403
    assert import_claims(client, admin, b"not json").status_code == 422
    assert import_claims(client, admin, b'{"claims": {}}').status_code == 422

    broken = [
        imported | {"claim_id": "IMP-2", "region": "nowhere", "sources": []},
        imported | {"claim_id": "IMP/3", "sources": []},
        imported | {"claim_id": "IMP-4", "resolution": None, "sources": []},
        imported | {"claim_id": "IMP-5"},
        "not a claim",
    ]
    report = import_claims(client, admin, [imported, *broken]).json()
    assert report["saved"] is False
    named = {problem["claim"] for problem in report["problems"]}
    assert named == {"IMP-2", "IMP/3", "IMP-4", "IMP-5", "Claim 6"}
    assert session.get(Claim, "IMP-1") is None

    checked = import_claims(client, admin, [imported], check_only=True).json()
    assert (checked["saved"], checked["added"]) == (False, ["IMP-1"])
    assert session.get(Claim, "IMP-1") is None

    assert import_claims(client, admin, [imported]).json()["saved"] is True
    session.expire_all()
    assert len(session.get(Claim, "IMP-1").chunks) == 2
    again = import_claims(client, admin, [imported]).json()
    assert (again["saved"], again["skipped"]) == (False, ["IMP-1"])
