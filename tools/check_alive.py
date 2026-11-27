"""Open the page of every vacancy the database still counts as current and report which ones are gone (404/410).
Read-only: no Telegram, no database changes.

  python -m tools.check_alive               # vacancies seen in the last 14 days
  python -m tools.check_alive --days 30
"""
from __future__ import annotations

import argparse
import sqlite3
import sys

import requests

from src.config import CONFIG_DIR, ROOT, load_settings
from src.utils.http import HttpClient, RobotsDisallowed


def classify(url: str, http) -> tuple[str, str]:
    """('alive'|'gone'|'unknown', detail). Only 404/410 count as gone; anything else that fails cannot tell."""
    try:
        http.get(url)
    except RobotsDisallowed:
        return "unknown", "robots.txt"
    except requests.HTTPError as exc:
        code = exc.response.status_code if exc.response is not None else 0
        return ("gone" if code in (404, 410) else "unknown"), f"HTTP {code}"
    except Exception as exc:  # noqa: BLE001
        return "unknown", type(exc).__name__
    return "alive", "HTTP 200"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14, help="only vacancies seen within the last N days")
    args = ap.parse_args(argv)
    settings = load_settings(CONFIG_DIR / "settings.yaml")
    h = settings["http"]
    http = HttpClient(user_agent=h["user_agent"], timeout=h["timeout"], retries=1, min_delay=h["min_delay_seconds"],
                      respect_robots=h["respect_robots_txt"])
    conn = sqlite3.connect(ROOT / settings["database"]["path"])
    rows = conn.execute("SELECT bank_id, title, location, canonical_url, last_seen FROM jobs "
                        "WHERE last_seen >= date('now', ?) ORDER BY bank_id, title", (f"-{args.days} days",)).fetchall()
    seen, results = {}, []
    for bank, title, loc, url, last in rows:
        if url not in seen:
            seen[url] = classify(url, http)
        results.append((seen[url][0], seen[url][1], bank, title, loc or "-", last[:10], url))
    # a source whose every checked page answers 404 has broken links rather than a dozen closed vacancies
    per_bank: dict[str, list[str]] = {}
    for r in results:
        per_bank.setdefault(r[2], []).append(r[0])
    suspect = {b for b, st in per_bank.items() if len(st) >= 2 and all(x == "gone" for x in st)}
    results = [("suspect" if r[0] == "gone" and r[2] in suspect else r[0], *r[1:]) for r in results]
    order = {"gone": 0, "suspect": 1, "unknown": 2, "alive": 3}
    for status, detail, bank, title, loc, last, url in sorted(results, key=lambda r: (order[r[0]], r[2], r[3])):
        print(f"{status.upper():8} {detail:14} {bank[:26]:26} | {title[:64]} | {loc[:22]} | seen {last} | {url}")
    counts = {k: sum(1 for r in results if r[0] == k) for k in order}
    print(f"\nChecked {len(results)} vacancies seen in the last {args.days} days: {counts['alive']} alive, "
          f"{counts['gone']} GONE (404/410), {counts['suspect']} SUSPECT (every page of that source answers 404: broken links), "
          f"{counts['unknown']} could not be checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
