"""Create the tables and load claims.

  python scripts/seed.py                       load the fictional demo claims and users
  python scripts/seed.py --file F --kind K     import claims from your own JSON file
  python scripts/seed.py --reindex             rebuild search passages after changing the
                                               embedding model

Run it with the backend's virtual environment active.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.database import get_engine, open_session, upgrade_schema  # noqa: E402
from app.models import Claim  # noqa: E402
from app.services.claims import import_claims, index_claims  # noqa: E402
from app.services.embeddings import get_embedder  # noqa: E402
from app.services.seed import read_claims, seed_claims, seed_users  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--file", type=Path, help="JSON file of claims to import")
    parser.add_argument("--kind", choices=["historical", "new"], default="historical")
    parser.add_argument("--reindex", action="store_true")
    args = parser.parse_args()

    settings, embedder = get_settings(), get_embedder()
    upgrade_schema(get_engine())
    with open_session() as session:
        if args.reindex:
            claims = session.scalars(select(Claim).where(Claim.kind == "historical")).all()
            index_claims(claims, embedder)
            session.commit()
            print(f"Reindexed {len(claims)} claims with {embedder.model}.")
        elif args.file:
            added = import_claims(
                session, read_claims(args.file), args.kind, embedder, synthetic=False
            )
            print(f"Added {len(added)} claims: {', '.join(added) or 'none were new'}")
        else:
            if settings.app_env == "production":
                parser.error("Demo data cannot be loaded when APP_ENV=production.")
            seed_users(session, settings)
            added = seed_claims(session, settings.data_dir, embedder)
            print(f"Added {len(added)} fictional claims.")


if __name__ == "__main__":
    main()
