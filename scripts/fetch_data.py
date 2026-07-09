"""Optional network fetch for Setlist.fm / MusicBrainz (not required for demo)."""

from __future__ import annotations

import argparse

from app.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Show what would be fetched")
    args = parser.parse_args()
    settings = get_settings()
    settings.ensure_dirs()
    if args.dry_run:
        print("Bundled cache already ships with demo data under data/cache/")
        print("Optional: set SETLISTFM_API_KEY and extend scripts/fetch_data.py for live pulls.")
        return
    print("Using bundled cache — no network fetch required. Run: make demo")


if __name__ == "__main__":
    main()
