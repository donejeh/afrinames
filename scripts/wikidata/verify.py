"""Validate name items, public usage citations and aggregate usage counts.

Usage: python3 scripts/wikidata/verify.py register.csv name-items.csv counts.json
The label query runs online. No full person labels are saved to disk.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import unicodedata as ud

from fetch import query

BASE = "https://www.wikidata.org/wiki/"


def public_usage(results, wanted):
    matched = set()
    for item in results["results"]["bindings"]:
        url = BASE + item["person"]["value"].rsplit("/", 1)[-1]
        if url not in wanted:
            continue
        words = ud.normalize("NFC", item["label"]["value"]).split()
        for token in words:
            matched.add((url, token))
    return matched


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(register, items, counts):
    name_items = {(r["source"], r["name"], r["kind"]) for r in read_rows(items)}
    occurrences = json.loads(counts.read_text(encoding="utf-8"))
    rows = read_rows(register)
    urls = {r["source_b"] for r in rows if r["kind_b"] == "usage" and r["source_b"].startswith(BASE)}
    matches = set()
    if urls:
        text = Path(__file__).with_name("usage.rq").read_text(encoding="utf-8")
        matches = public_usage(query(text), urls)
    checked, errors = Counter(), []
    for row in rows:
        name = row["name"]
        if row["doi_a"] and row["source_b"].startswith("https://doi.org/"):
            if occurrences.get(name, 0) < 2:
                errors.append(f"{name} lacks two citizen labels")
            checked["aggregate"] += 1
        for side in ("a", "b"):
            source, role = row["source_" + side], row["kind_" + side]
            if not source.startswith(BASE):
                continue
            if role == "usage":
                if (source, name) not in matches:
                    errors.append(f"{name} absent from the cited public label")
                checked["public labels"] += 1
            else:
                if (source, name, role) not in name_items:
                    errors.append(f"{name} absent from the cited name items for {role}")
                checked["name items"] += 1
    if errors:
        raise SystemExit("\n".join(errors))
    print("Matched", dict(checked))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("register", "items", "counts"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    audit(args.register, args.items, args.counts)
