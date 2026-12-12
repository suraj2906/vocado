"""Onboard a company from JSON: python scripts/onboard.py onboarding/example-company.json [--db vocado.db]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import connect  # noqa: E402
from app.onboarding import create_company  # noqa: E402


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    db = args[args.index("--db") + 1] if "--db" in args else None
    cfg = json.load(open(args[0], encoding="utf-8"))
    try:
        co = create_company(connect(db), cfg)
    except ValueError as e:
        sys.exit(f"Not onboarded: {e}")
    print(f"Onboarded '{co['name']}' (slug {co['slug']}).\nDashboard API key (share privately with the owner): {co['api_key']}")
    print(f"Voice endpoint: /api/voice/{co['slug']}/turn   Greeting: /api/voice/{co['slug']}/greeting")


if __name__ == "__main__":
    main()
