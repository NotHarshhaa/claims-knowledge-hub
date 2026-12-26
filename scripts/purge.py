"""Delete old analyses, withdrawn documents and audit events.

  python scripts/purge.py --withdrawn-days 90                 show what would be deleted
  python scripts/purge.py --withdrawn-days 90 --apply         delete it

Only the kinds you give an age for are touched. Claims and their documents are never deleted.
Run it with the backend's virtual environment active, for example once a night.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.core.database import get_engine, open_session, upgrade_schema  # noqa: E402
from app.services.retention import delete_expired, find_expired  # noqa: E402
from app.services.storage import get_storage  # noqa: E402


def days(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--analysis-days", type=days, help="analyses older than this")
    parser.add_argument("--withdrawn-days", type=days, help="documents withdrawn longer ago")
    parser.add_argument("--audit-days", type=days, help="audit events older than this")
    parser.add_argument("--apply", action="store_true", help="delete instead of only listing")
    args = parser.parse_args()
    ages = {
        "analysis_days": args.analysis_days,
        "withdrawn_days": args.withdrawn_days,
        "audit_days": args.audit_days,
    }
    if not any(ages.values()):
        parser.error("Give at least one age, for example --withdrawn-days 90.")

    upgrade_schema(get_engine())
    with open_session() as session:
        expired = find_expired(session, **ages)
        counts = (
            f"{len(expired.analyses)} analyses, {len(expired.documents)} withdrawn documents and "
            f"{len(expired.audit_events)} audit events"
        )
        if args.apply:
            delete_expired(session, expired, get_storage())
            print(f"Deleted {counts}.")
        else:
            print(f"Would delete {counts}. Add --apply to delete them.")


if __name__ == "__main__":
    main()
