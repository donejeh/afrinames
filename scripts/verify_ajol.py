"""Check usage-only references in Nigerian journals indexed by African Journals Online.

Use three unmodified CSVs from P. Alonso-Álvarez (2025), AJOL dataset v2
https://doi.org/10.5281/zenodo.15383374 (CC BY 4.0).

python3 scripts/verify_ajol.py data/ng/verified.csv path/to/csvs
"""
import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import unicodedata
from urllib.parse import urlsplit

if __package__:
    from .bylines import prefix, primary_prefix
else:
    from bylines import prefix, primary_prefix

CHECKSUMS = {
    "ajol_journals.csv": "9b8ab114751dc358154c31c877288782a409832be91dfcdaeb478bfc25c3fde9",
    "ajol_pub.csv": "f0e2ee32c03e36d75f66f769f2288698a3bc72f64c1406493d1887f8f0bae1bb",
    "ajol_pub_author.csv": "f872e5917231d026a5bdac41e6acf9e843294c3871bf52c2428e39f99a30a97c",
}


def rows(path):
    if path.name in CHECKSUMS and hashlib.sha256(path.read_bytes()).hexdigest() != CHECKSUMS[path.name]:
        raise ValueError(f"Expected the v2 snapshot of {path.name}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def check(register, directory):
    requests = defaultdict(set)
    prefixes = defaultdict(set)
    for row in rows(register):
        url = row["source_b"]
        if urlsplit(url).hostname != "www.ajol.info":
            continue
        if row["kind_b"] != "usage":
            raise ValueError(f"AJOL supports spelling only for {row['name']}")
        requests[url].add(row["name"])
        prefixes[url].add(primary_prefix(row))
    count = sum(map(len, requests.values()))
    if not count:
        raise SystemExit("No AJOL evidence to audit")
    journals = {j["source_id"] for j in rows(directory / "ajol_journals.csv") if j["country"] == "Nigeria"}
    works = {}
    for article in rows(directory / "ajol_pub.csv"):
        url = article["article_url"]
        if url in requests and article["source_id"] in journals:
            publisher = prefix(article["doi"])
            if publisher and publisher in prefixes[url]:
                raise ValueError(f"Repeated DOI prefix at {url}")
            works[article["id"]] = url
    for author in rows(directory / "ajol_pub_author.csv"):
        url = works.get(author["id"])
        if url:
            requests[url].difference_update(unicodedata.normalize("NFC", author["author"]).split())
    missing = {name for names in requests.values() for name in names}
    if missing:
        raise SystemExit("Unmatched AJOL author token: " + ", ".join(sorted(missing)))
    print(f"Matched {count} spelling citations in Nigerian journals indexed by AJOL.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    check(args.register, args.directory)
