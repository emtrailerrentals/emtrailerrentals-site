#!/usr/bin/env python3
"""Bake trailer prices into static HTML.

Source of truth:
  1. If env var SHEET_CSV_URL is set: fetch the published-to-web Google Sheet CSV,
     validate it, and update data/prices.json to match.
  2. Otherwise (or if the fetch fails validation): use data/prices.json as-is.

Then render every file under templates/ (which contain {{TOKEN}} placeholders)
into the same relative path at the repo root. The live site is always pure
static HTML - no client-side fetching.

IMPORTANT FOR EDITORS: the files listed under templates/ are the SOURCE for
their counterparts at the repo root. Edit the template, not the root file -
the nightly build overwrites root files from templates.

Exits non-zero (deploy blocked) on any validation failure or leftover token.
"""
import csv
import io
import json
import os
import sys
import urllib.request

# Local module, beside this file. Added to the path explicitly so the build works
# however it is invoked -- python -I, for one, does not put the script directory
# on sys.path, and the nightly sync must not depend on how it happens to be run.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trailer_cards  # renders the fleet cards from data/trailers.json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(ROOT, "templates")
PRICES_JSON = os.path.join(ROOT, "data", "prices.json")

# Trailers that must always exist (their pages are live). New trailers may be
# added as extra Sheet rows; each gets {{SLUG_DAY}} etc. tokens automatically.
REQUIRED = ("utility", "dump", "enclosed")
# Sanity bounds: a Sheet typo like 950 instead of 95 must not go live.
BOUNDS = {"day": (20, 300), "week": (100, 2000), "month": (400, 6000)}


def fail(msg):
    print(f"PRICE BUILD FAILED: {msg}", file=sys.stderr)
    sys.exit(1)


def validate(prices):
    for t in REQUIRED:
        if t not in prices:
            fail(f"missing required trailer '{t}'")
    for t, p in prices.items():
        if not t.replace("-", "").isalnum():
            fail(f"bad trailer name '{t}' (letters/numbers/hyphens only)")
        for period, (lo, hi) in BOUNDS.items():
            v = p.get(period)
            if not isinstance(v, int):
                fail(f"{t}.{period} is not a whole number: {v!r}")
            if not lo <= v <= hi:
                fail(f"{t}.{period}={v} outside sane range {lo}-{hi} - refusing to publish")
        if not p["day"] < p["week"] < p["month"]:
            fail(f"{t}: expected day < week < month, got {p}")


def from_sheet(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        text = r.read().decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        fail("sheet CSV is empty")
    prices = {}
    for row in rows:
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        name = row.get("trailer", "").lower().replace(" ", "-")
        if not name:
            continue
        try:
            parsed = {p: int(row[p].replace("$", "").replace(",", "")) for p in ("day", "week", "month")}
        except (KeyError, ValueError) as e:
            fail(f"bad row for '{name}': {e} (need numeric day, week, month columns)")
        # Two rows for one trailer used to mean the last one silently won, and
        # whichever price that was got published everywhere and sent to Google
        # Ads as the conversion value. A duplicate is usually a half-finished
        # edit in the Sheet, so stop rather than pick one.
        if name in prices and prices[name] != parsed:
            fail(f"the Sheet has two different rows for '{name}': "
                 f"${prices[name]['day']}/{prices[name]['week']}/{prices[name]['month']} and "
                 f"${parsed['day']}/{parsed['week']}/{parsed['month']}. "
                 f"Delete or fix one of them -- otherwise whichever comes last wins, "
                 f"and that price goes on every page and to Google Ads as the booking value.")
        prices[name] = parsed
    return prices


def main():
    url = os.environ.get("SHEET_CSV_URL", "").strip()
    if url:
        print(f"Fetching prices from Google Sheet...")
        prices = from_sheet(url)
        validate(prices)
        with open(PRICES_JSON, "w", encoding="utf-8", newline="\n") as f:
            json.dump(prices, f, indent=2)
            f.write("\n")
        print("Sheet OK - data/prices.json updated.")
    else:
        print("SHEET_CSV_URL not set - using committed data/prices.json.")
        with open(PRICES_JSON, encoding="utf-8") as f:
            prices = json.load(f)
        validate(prices)

    tokens = {}
    for t in prices:
        for p in ("day", "week", "month"):
            v = prices[t][p]
            key = t.upper().replace("-", "_")
            tokens[f"{key}_{p.upper()}"] = f"{v:,}"       # display: 1,700
            tokens[f"{key}_{p.upper()}_RAW"] = str(v)      # JS/schema: 1700

    rendered = 0
    for dirpath, _, files in os.walk(TEMPLATES):
        for name in files:
            if name == "README.md":  # folder documentation, not a template
                continue
            # Anything in here gets published to the site, so publish only the
            # kinds of file the site is made of. An editor backup or a stray
            # index.html.bak left in templates/ used to become a real page at
            # that address, indexable and linkable, with nobody the wiser.
            if os.path.splitext(name)[1].lower() not in (".html", ".js", ".txt", ".md", ".xml", ".json", ".css"):
                print(f"skipping templates/{os.path.relpath(os.path.join(dirpath, name), TEMPLATES)}"
                      f" - not a kind of file this site publishes")
                continue
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, TEMPLATES)
            with open(src, encoding="utf-8-sig") as f:
                content = f.read()
            # Fleet cards first: what they emit contains price tokens.
            # The manifest's own checks raise ValueError, and each one is worded
            # to say what to change. Printed as a traceback they read as a crash,
            # so say them plainly instead.
            try:
                content = trailer_cards.expand(content, "templates/" + rel.replace(os.sep, "/"))
            except ValueError as e:
                fail(str(e))
            for k, v in tokens.items():
                content = content.replace("{{" + k + "}}", v)
            if "{{" in content:
                line = next(l for l in content.splitlines() if "{{" in l)
                fail(f"unresolved token in {rel}: {line.strip()[:120]}")
            dest = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            rendered += 1

    print(f"Rendered {rendered} files. Prices: " + ", ".join(
        f"{t} ${p['day']}/{p['week']}/{p['month']}" for t, p in prices.items()))


if __name__ == "__main__":
    main()
