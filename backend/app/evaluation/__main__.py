"""Evaluate retrieval and reasoning on the fictional data.

Run from the backend folder:  python -m app.evaluation [--output report.json]

Uses a temporary in-memory database and the AI providers set in .env.
"""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, help="also write the full report to this JSON file")
    args = parser.parse_args()

    # Set before the settings are read, so the real database is never touched.
    os.environ["DATABASE_URL"] = "sqlite://"
    from app.core.config import get_settings
    from app.core.database import get_engine, open_session, upgrade_schema
    from app.evaluation.runner import load_cases, run_case, summarize
    from app.services.embeddings import get_embedder
    from app.services.seed import seed_claims

    data_dir = get_settings().data_dir
    upgrade_schema(get_engine())
    with open_session() as session:
        seed_claims(session, data_dir, get_embedder())
        results = [run_case(session, case) for case in load_cases(data_dir)]

    for result in results:
        print(f"{'FAIL' if result.failures else 'pass'}  {result.scenario:<24} {result.id}")
        for failure in result.failures:
            print(f"      {failure}")
    summary = summarize(results)
    print(json.dumps(summary, indent=2))
    if args.output:
        report = {"summary": summary, "cases": [asdict(result) for result in results]}
        args.output.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return 0 if summary["passed"] == summary["cases"] else 1


if __name__ == "__main__":
    sys.exit(main())
