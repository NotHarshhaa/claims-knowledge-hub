"""Shared by the API tests."""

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


def upload(client, headers, claim_id, data, content_type="text/plain", **fields):
    form = {"title": "Report", "evidence_type": "incident_report", **fields}
    files = {"file": ("upload.bin", data, content_type)}
    return client.post(f"{API}/claims/{claim_id}/evidence", data=form, files=files, headers=headers)
