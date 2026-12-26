"""Create an admin account and print its temporary password.

  python scripts/create_admin.py --email you@example.com --name "Your Name"

Use it once for the first account. That admin can then add everyone else in the dashboard.
Run it with the backend's virtual environment active.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from pydantic import ValidationError  # noqa: E402

from app.core.database import get_engine, open_session, upgrade_schema  # noqa: E402
from app.core.security import generate_password  # noqa: E402
from app.models import User  # noqa: E402
from app.schemas.auth import Role, UserCreate  # noqa: E402
from app.services.accounts import set_password  # noqa: E402
from app.services.audit import record_audit  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    try:
        account = UserCreate(email=args.email, full_name=args.name, role=Role.ADMIN)
    except ValidationError as error:
        parser.error(error.errors()[0]["msg"].removeprefix("Value error, "))

    upgrade_schema(get_engine())
    with open_session() as session:
        if session.get(User, account.email):
            parser.error(f"There is already an account for {account.email}.")
        password = generate_password()
        user = User(**account.model_dump(mode="json"), session_version=0)
        set_password(user, password, temporary=True)
        session.add(user)
        record_audit(session, "scripts/create_admin.py", "user.create", user.email, role=user.role)
    print(f"Created {account.email}. Temporary password: {password}")
    print("It has to be replaced at the first sign-in.")


if __name__ == "__main__":
    main()
