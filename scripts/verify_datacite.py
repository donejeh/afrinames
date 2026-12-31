"""Recheck the register's DataCite DOI evidence against public CC0 metadata.

python3 scripts/verify_datacite.py data/ng/verified.csv
A local cache from a DataCite affiliation query is also supported via --cache.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.datacite.org/dois/"
FIELDS = {"given": "givenName", "family": "familyName"}


def datacite_pages(wanted):
    # Query only DOI identifiers. Never send dictionary spellings or author names.
    identifiers = sorted(wanted)
    for start in range(0, len(identifiers), 60):
        batch = identifiers[start:start + 60]
        if not all(re.fullmatch(r"10[.][0-9]{4,9}/[-._:a-z0-9/]+", doi) for doi in batch):
            raise ValueError("Unexpected DataCite DOI format")
        query = "doi:(" + " OR ".join(f'"{doi}"' for doi in batch) + ")"
        params = {"query": query, "page[size]": 100, "fields[dois]": "doi,creators"}
        url = BASE.rstrip("/") + "?" + urlencode(params)
        for attempt in range(4):
            time.sleep(1 + 5 * attempt)
            request = Request(url, headers={"User-Agent": "AfriNames (https://github.com/donejeh/afrinames)",
                                            "Accept-Encoding": "gzip"})
            try:
                with urlopen(request, timeout=90) as response:
                    raw = response.read()
                    if response.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                page = json.loads(raw)
                break
            except (OSError, ValueError):
                if attempt == 3:
                    raise
        yield page


def cached_pages(cache):
    for path in sorted(cache.glob("*.gz")):
        with gzip.open(path) as stream:
            yield json.load(stream)


def tokens(creator):
    affiliations = (a.get("name") if isinstance(a, dict) else a
                    for a in creator.get("affiliation", []))
    if not any(re.search(r"\bNigeria\b", a or "", re.I) for a in affiliations):
        return
    for kind, field in FIELDS.items():
        for token in (creator.get(field) or "").split():
            yield unicodedata.normalize("NFC", token), kind


def check(register, cache=None):
    wanted = defaultdict(set)
    with register.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            for side in ("a", "b"):
                url = row["source_" + side]
                if url.startswith(BASE):
                    doi = url[len(BASE):].lower()
                    wanted[doi].add((row["name"], row["kind_" + side]))
    count = sum(map(len, wanted.values()))
    if not count:
        raise SystemExit("No DataCite records in this file")
    for page in cached_pages(cache) if cache else datacite_pages(wanted):
        for item in page["data"]:
            record = item["attributes"]
            doi = record["doi"].lower()
            if doi not in wanted:
                continue
            for creator in record["creators"]:
                wanted[doi].difference_update(tokens(creator))
            if not wanted[doi]:
                del wanted[doi]
        if not wanted:
            break
    if wanted:
        raise SystemExit(f"Review {len(wanted)} DataCite records, starting with {next(iter(wanted))}")
    print(f"Matched {count} DataCite spelling and role citations with Nigerian affiliations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    check(args.register, args.cache)
