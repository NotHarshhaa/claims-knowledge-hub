import pytest

from app.models import User
from app.services.accounts import MAX_FAILURES
from tests.helpers import API

NEW_PASSWORD = "a-much-better-password"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def log_in(client, email, password):
    return client.post(f"{API}/auth/login", data={"username": email, "password": password})


@pytest.fixture
def account(client, sign_in, session):
    """A new adjuster who has already replaced the temporary password."""
    email = "new.person@example.test"
    if old := session.get(User, email):
        session.delete(old)
        session.commit()
    body = {"email": email, "full_name": "New Person", "role": "adjuster", "regions": ["west"]}
    created = client.post(f"{API}/users", json=body, headers=sign_in("admin"))
    assert created.status_code == 201, created.text
    return email, created.json()["temporary_password"]


def test_a_new_user_must_replace_the_temporary_password(client, account):
    email, temporary = account
    first = bearer(log_in(client, email, temporary).json()["access_token"])
    assert client.get(f"{API}/auth/me", headers=first).json()["must_change_password"] is True
    blocked = client.get(f"{API}/claims", headers=first)
    assert blocked.status_code == 403
    assert blocked.headers["x-password-change"] == "required"

    def change(current, new, headers=first):
        body = {"current_password": current, "new_password": new}
        return client.post(f"{API}/auth/password", json=body, headers=headers)

    assert change("wrong", NEW_PASSWORD).status_code == 403
    assert change(temporary, "short").status_code == 422
    assert change(temporary, temporary).status_code == 422
    changed = change(temporary, NEW_PASSWORD)
    assert changed.status_code == 200

    second = bearer(changed.json()["access_token"])
    assert client.get(f"{API}/claims", headers=second).status_code == 200
    assert client.get(f"{API}/auth/me", headers=first).status_code == 401
    assert log_in(client, email, temporary).status_code == 401
    assert log_in(client, email, NEW_PASSWORD).status_code == 200


def test_signing_out_everywhere_ends_every_session(client, account):
    tokens = [log_in(client, *account).json()["access_token"] for _ in range(2)]
    done = client.post(f"{API}/auth/sign-out-everywhere", headers=bearer(tokens[0]))
    assert done.status_code == 204
    for token in tokens:
        assert client.get(f"{API}/auth/me", headers=bearer(token)).status_code == 401
    assert log_in(client, *account).status_code == 200


def test_repeated_failures_block_the_account_for_a_while(client, sign_in, account):
    email, password = account
    for _ in range(MAX_FAILURES - 1):
        assert log_in(client, email, "wrong").status_code == 401
    assert log_in(client, email, password).status_code == 200  # Starts the count again.
    for _ in range(MAX_FAILURES):
        assert log_in(client, email, "wrong").status_code == 401
    assert log_in(client, email, password).status_code == 429
    assert log_in(client, "someone.else@example.test", "wrong").status_code == 401

    reset = client.post(f"{API}/users/{email}/reset-password", headers=sign_in("admin")).json()
    assert log_in(client, email, reset["temporary_password"]).status_code == 200


def test_changes_to_an_account_apply_at_once(client, sign_in, account):
    email, _ = account
    headers = bearer(log_in(client, *account).json()["access_token"])
    path = f"{API}/users/{email}"
    body = {"full_name": "New Person", "role": "supervisor", "regions": ["east", "east"]}

    changed = client.put(path, json=body, headers=sign_in("admin")).json()
    assert (changed["role"], changed["regions"]) == ("supervisor", ["east"])
    assert client.get(f"{API}/auth/me", headers=headers).json()["role"] == "supervisor"

    client.put(path, json=body | {"is_active": False}, headers=sign_in("admin"))
    client.put(path, json=body | {"is_active": True}, headers=sign_in("admin"))
    # A session from before the account was turned off does not come back to life.
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 401

    reset = client.post(f"{path}/reset-password", headers=sign_in("admin")).json()
    assert log_in(client, *account).status_code == 401
    assert log_in(client, email, reset["temporary_password"]).status_code == 200


def test_accounts_are_checked(client, sign_in):
    admin = sign_in("admin")
    good = {"email": "x@example.test", "full_name": "X", "role": "adjuster", "regions": ["west"]}
    for change, status in (
        ({"email": "not-an-email"}, 422),
        ({"regions": []}, 422),
        ({"role": "owner"}, 422),
        ({"email": " ADJUSTER@example.test "}, 409),
    ):
        assert client.post(f"{API}/users", json=good | change, headers=admin).status_code == status
    for path in ("nobody@example.test", "nobody@example.test/reset-password"):
        method = client.post if path.endswith("password") else client.put
        assert method(f"{API}/users/{path}", json=good, headers=admin).status_code == 404


def test_admins_cannot_lock_themselves_out(client, sign_in):
    admin, path = sign_in("admin"), f"{API}/users/admin@example.test"
    body = {"full_name": "Demo Admin", "role": "admin", "regions": []}
    assert client.put(path, json=body, headers=admin).status_code == 200
    assert client.put(path, json=body | {"is_active": False}, headers=admin).status_code == 409
    demoted = body | {"role": "supervisor", "regions": ["west"]}
    assert client.put(path, json=demoted, headers=admin).status_code == 409


@pytest.mark.parametrize("role", ["adjuster", "supervisor"])
def test_only_admins_manage_accounts(client, sign_in, role):
    headers = sign_in(role)
    body = {"email": "y@example.test", "full_name": "Y", "role": "admin"}
    path = f"{API}/users/admin@example.test"
    assert client.get(f"{API}/users", headers=headers).status_code == 403
    assert client.post(f"{API}/users", json=body, headers=headers).status_code == 403
    assert client.put(path, json=body, headers=headers).status_code == 403
    assert client.post(f"{path}/reset-password", headers=headers).status_code == 403
