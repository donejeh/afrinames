"""Verify only the DOAJ usage citations in the evidence register.

python3 scripts/verify_doaj.py data/ng/verified.csv
Article metadata is published under CC0 (https://doaj.org/terms/).
"""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.parse import quote
from urllib.request import Request, urlopen

if __package__:
    from .bylines import prefix, primary_prefix
else:
    from bylines import prefix, primary_prefix

BASE = "https://doaj.org/article/"


def records(wanted):
    ids = sorted(wanted)
    for offset in range(0, len(ids), 40):
        query = "id:(" + " OR ".join(ids[offset:offset + 40]) + ")"
        url = "https://doaj.org/api/v4/search/articles/" + quote(query) + "?pageSize=50"
        time.sleep(1.1)
        request = Request(url, headers={"User-Agent": "AfriNames (https://github.com/donejeh/afrinames)"})
        with urlopen(request, timeout=60) as response:
            yield from json.load(response)["results"]


def check(register):
    wanted = defaultdict(set)
    prefixes = defaultdict(set)
    with register.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            url = row["source_b"]
            if url.startswith(BASE):
                article = url[len(BASE):]
                if row["kind_b"] != "usage" or not re.fullmatch("[0-9a-f]{32}", article):
                    raise ValueError(f"Unexpected DOAJ citation for {row['name']}")
                wanted[article].add(row["name"])
                prefixes[article].add(primary_prefix(row))
    count = sum(map(len, wanted.values()))
    if not count:
        raise SystemExit("No DOAJ citations in this file")
    for record in records(wanted):
        identifiers = record["bibjson"].get("identifier", [])
        publishers = {prefix(i["id"]) for i in identifiers if i["type"] == "doi"} - {""}
        primary = prefixes[record["id"]] - {""}
        if primary and (not publishers or primary & publishers):
            raise ValueError(f"Missing or repeated DOI prefix in {record['id']}")
        for author in record["bibjson"].get("author", []):
            if any(re.search(r"\bNigeria\b", a, re.I) for a in author.get("affiliations", [])):
                wanted[record["id"]].difference_update(unicodedata.normalize("NFC", author["name"]).split())
    missing = {name for names in wanted.values() for name in names}
    if missing:
        raise SystemExit("Unmatched DOAJ author token: " + ", ".join(sorted(missing)))
    print(f"Matched {count} DOAJ author spellings and affiliations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    check(parser.parse_args().register)
