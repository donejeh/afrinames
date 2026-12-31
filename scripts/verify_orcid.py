"""Check name tokens and Nigerian country fields against the Easy ORCID snapshot.

Run with the unchanged records.jsonl.gz from https://zenodo.org/records/13333068.
The snapshot is read locally. No bylines are exported.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import unicodedata

BASE = "https://orcid.org/"
MD5 = "8829b83ba498b901fc7a1d7320040520"  # Zenodo's published file checksum


def check(register, archive):
    expected = defaultdict(set)
    with register.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["source_b"].startswith(BASE):
                if row["kind_b"] != "usage":
                    raise ValueError("Use the ORCID name only to corroborate spelling")
                expected[row["source_b"][len(BASE):]].add(row["name"])
    count = sum(map(len, expected.values()))
    if not count:
        raise ValueError("No ORCID references")
    digest = hashlib.md5(usedforsecurity=False)
    with archive.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != MD5:
        raise ValueError("Expected the unchanged 2024 Easy ORCID snapshot")
    with gzip.open(archive) as records:
        for raw in records:
            if b'"NG"' not in raw:
                continue
            record = json.loads(raw)
            identifier = record["orcid"]
            if identifier in expected and "NG" in (record.get("countries") or []):
                words = unicodedata.normalize("NFC", record["name"]).split()
                expected[identifier].difference_update(words)
    missing = {n for names in expected.values() for n in names}
    if missing:
        raise SystemExit("Unmatched ORCID citations for " + ", ".join(sorted(missing)))
    print(f"Matched {count} ORCID spelling references with country NG.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    check(args.register, args.archive)
