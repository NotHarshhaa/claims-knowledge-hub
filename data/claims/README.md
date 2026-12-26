# Your own claim files

Admins can import claim files in the dashboard, from the list of resolved claims.
To do it from the command line instead, put them here and run `python scripts/seed.py --file data/claims/<file>.json --kind historical`.
The format is the same as `data/synthetic/historical_claims.json`.

Git ignores everything in this folder except this file, so real records are not committed by accident.
