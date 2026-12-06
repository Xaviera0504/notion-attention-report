"""Archive the latest App Store reviews (US) so the review history grows over time.

Apple's public reviews feed returns at most 10 pages x 50 = 500 of the newest reviews.
Run this once a month. Each run adds only reviews not already saved (matched by review id).

    python3 fetch_reviews.py            # Notion (default app id)
    python3 fetch_reviews.py 1232780281 # any other app id, saved to its own file
"""
import csv, json, sys, time, urllib.request
from pathlib import Path

APP_ID = sys.argv[1] if len(sys.argv) > 1 else "1232780281"   # Notion iPhone app
OUT = Path(__file__).parent / "reviews_archive" / f"reviews_us_{APP_ID}.csv"
FIELDS = ["id", "date", "rating", "version", "title", "text"]


def fetch(page):
    url = f"https://itunes.apple.com/us/rss/customerreviews/page={page}/id={APP_ID}/sortby=mostrecent/json"
    req = urllib.request.Request(url, headers={"User-Agent": "review-archive/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["feed"].get("entry", [])


OUT.parent.mkdir(exist_ok=True)
have = {}
if OUT.exists():
    with OUT.open(newline="", encoding="utf-8") as f:
        have = {r["id"]: r for r in csv.DictReader(f)}
before = len(have)

for page in range(1, 11):
    try:
        entries = fetch(page)
    except Exception as e:           # stop quietly if Apple returns nothing for a page
        print(f"page {page}: stopped ({e})")
        break
    for e in entries:
        if "im:rating" not in e:      # the first entry on page 1 can be app info, not a review
            continue
        rid = e["id"]["label"]
        have[rid] = {"id": rid, "date": e["updated"]["label"], "rating": e["im:rating"]["label"],
                     "version": e.get("im:version", {}).get("label", ""),
                     "title": e["title"]["label"], "text": e["content"]["label"]}
    time.sleep(1)                    # be polite

rows = sorted(have.values(), key=lambda r: r["date"])
with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)
print(f"saved {len(rows)} reviews ({len(rows) - before} new) -> {OUT.name}; range {rows[0]['date'][:10]} to {rows[-1]['date'][:10]}")
