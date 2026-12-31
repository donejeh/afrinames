"""Match Nigerian book citations to printed author headings and bylines.

Requires Poppler pdftotext and the public National Bibliography PDFs named by year.
"""

import argparse
import csv
import hashlib
import re
import subprocess
from pathlib import Path

BASE = "https://nigeriareposit.nln.gov.ng/server/api/core/bitstreams/"
BOOKS = {
    "2013": (
        "5897272e-fa65-4d20-98a9-244985ba9267",
        16,
        368,
        "1243324591763fcb32b1c2a1a2508bbd0b4a638f1b3f48ac6fa2522f3d0bc610",
    ),
    "2015": (
        "47011a09-d2c6-4aae-add2-a4a53c8cb6bb",
        16,
        166,
        "893872c11fdfecf40b17a2a3535546e47bbcdca6bc73970878dbd2a25b1ab847",
    ),
    "2002": (
        "8e78faa5-5497-4113-84eb-c1a72ab096ad",
        14,
        166,
        "125fae6d149b15fffc7629cce8139e5ca98e67ea234c17b1492b31ee419143d8",
    ),
}
HEADING = re.compile(r"([A-Z]{3,}), +([A-Z][a-z]{2,})(?:[.,]? +([A-Z][a-z]{2,}|[A-Z]))?[.]?")


def entries(folder, year):
    key, first, last, digest = BOOKS[year]
    path = folder / (year + ".pdf")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected {year} PDF")
    text = subprocess.check_output(
        ["pdftotext", "-raw", "-f", str(first), "-l", str(last), str(path.resolve()), "-"],
        encoding="utf-8",
    )
    for page_no, page in enumerate(text.split("\f"), first):
        lines = page.splitlines()
        for index, line in enumerate(lines):
            match = HEADING.fullmatch(line.strip())
            if not match:
                continue
            family, given, middle = match.groups()
            parts = []
            for after in lines[index + 1 : index + 13]:
                if HEADING.fullmatch(after.strip()):
                    break
                parts.append(after.strip())
            before, sep, _ = " ".join(parts).partition("ISBN")
            if not sep or "/" not in before:
                continue
            # The names must also appear together after the title slash in this entry.
            names = [given, family] if middle is None else [given, middle, family]
            byline = r"/\s*" + r"[ ,\.]+".join(names) + r"(?![a-z])"
            if not re.search(byline, before, re.IGNORECASE):
                continue
            url = BASE + key + f"/content#page={page_no}"
            yield url, family.title(), "family", names[:-1]
            yield url, given, "given", names[1:]


def audit(register, folder):
    expected = {year: set() for year in BOOKS}
    with register.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            for side in ["a", "b"]:
                url = row["source_" + side]
                if not url.startswith(BASE):
                    continue
                if row["source_b" if side == "a" else "source_a"].startswith(BASE):
                    raise ValueError("Cannot cite the bibliography twice")
                year = next(
                    (y for y, b in BOOKS.items() if url.startswith(BASE + b[0] + "/content#page=")),
                    None,
                )
                if not year:
                    raise ValueError("Unknown bibliography URL")
                expected[year].add((url, row["name"].casefold(), row["kind_" + side]))
    if not any(expected.values()):
        raise ValueError("No bibliography links")
    for year, wanted in expected.items():
        if not wanted:
            continue
        count = len(wanted)
        for url, name, kind, _ in entries(folder, year):
            wanted.discard((url, name.casefold(), kind))
        if wanted:
            raise ValueError(f"{year} mismatches {sorted(wanted)[:5]}")
        print(f"Checked {count} spellings in {year}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    audit(args.register, args.folder)
