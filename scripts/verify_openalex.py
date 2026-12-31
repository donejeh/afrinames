"""Verify OpenAlex usage citations in the evidence register.

python3 scripts/verify_openalex.py data/ng/verified.csv
OpenAlex article metadata is CC0 (https://help.openalex.org/access/pricing/).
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

BASE = "https://openalex.org/"


def records(wanted):
    ids = sorted(wanted)
    for offset in range(0, len(ids), 80):
        query = quote("|".join(ids[offset:offset + 80]))
        url = f"https://api.openalex.org/works?filter=openalex:{query}&per_page=100&select=id,doi,authorships"
        time.sleep(0.5)
        request = Request(url, headers={"User-Agent": "AfriNames (https://github.com/donejeh/afrinames)"})
        with urlopen(request, timeout=60) as response:
            yield from json.load(response)["results"]


def check(register):
    wanted = defaultdict(dict)
    with register.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            url = row["source_b"]
            if url.startswith(BASE):
                work = url[len(BASE):]
                if row["kind_b"] != "usage" or not re.fullmatch(r"W[0-9]+", work):
                    raise ValueError(f"Unexpected OpenAlex citation for {row['name']}")
                wanted[work][row["name"]] = primary_prefix(row)
    count = sum(map(len, wanted.values()))
    if not count:
        raise SystemExit("No OpenAlex citations in this file")
    for record in records(wanted):
        work = record["id"].removeprefix(BASE)
        doi = (record.get("doi") or "").lower().removeprefix("https://doi.org/")
        if not re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
            continue
        for author in record["authorships"]:
            if author.get("countries") != ["NG"]:
                continue
            if not any(re.search(r"\bNigeria\b", a, re.I) for a in author.get("raw_affiliation_strings") or []):
                continue
            for word in unicodedata.normalize("NFC", author.get("raw_author_name") or "").split():
                if word in wanted[work] and prefix(doi) != wanted[work][word]:
                    del wanted[work][word]
    missing = {name for names in wanted.values() for name in names}
    if missing:
        raise SystemExit("Unmatched OpenAlex citation or repeated DOI: " + ", ".join(sorted(missing)))
    print(f"Matched {count} OpenAlex author spellings and affiliations, with distinct DOIs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    check(parser.parse_args().register)
