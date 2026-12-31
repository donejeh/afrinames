"""Check candidate spellings against two locations in the NUC 2021 directory.

Usage: python3 verify_nuc.py directory.pdf candidates.csv > corroborated.csv
Requires Poppler's pdftotext executable. Candidate CSV must include a name column.
This check supplies one source, even when the spelling occurs in multiple places.
"""
import argparse
import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

URL = ("https://www.nuc.edu.ng/wp-content/uploads/2022/12/"
       "2021-Directory-of-Full-Professors-in-the-Nigerian-University-System-FINAL.pdf")
SHA256 = "a538c1442a0363f565a37cd53028848e264be79fd3e48bd4ddffe4197130c84d"
PROFILE = re.compile(r"^([A-Z][A-Z'’\-]+), ([\w’' .-]+?) is a Professor\b")
INDEX = re.compile(r"^([A-Z][A-Z'’\-]+) ([\w’' .-]+?),")
# Conservative shape checks for this specific print layout, not a naming policy.
SPELLING = re.compile(r"[A-Z][a-z]+(?:['’\-][A-Z]?[a-z]+)*")
HOLD = set("""alhaji alhaja prof professor king junior senior jnr snr sir doctor
the and rev reverend pastor priest prince princess chief elder miss mrs dr mr
surname name first school department faculty director captain
engineer major ii iii iv general barrister hon his lord""".split())


def corroborate(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Expected the pinned NUC 2021 PDF edition')
    raw = subprocess.check_output(['pdftotext', '-enc', 'UTF-8', '-layout', str(pdf.resolve()), '-'])
    pages = raw.decode('utf-8').rstrip('\f').split('\f')
    if len(pages) != 978:
        raise ValueError('Unexpected page count')
    # The alphabetical index has GIVEN [other given names] Surname, ...
    indexed = {}
    for page in pages[835:]:
        for line in page.splitlines():
            match = INDEX.match(' '.join(line.split()))
            if match:
                first, rest = match.groups()
                indexed.setdefault((first + ' ' + rest).casefold(), rest.split()[-1])
    # Profiles have SURNAME, Given [other given names] is a Professor ...
    # Only consider a profile if those exact fields recur in index order.
    evidence = {}
    for number, page in enumerate(pages[15:834], 16):
        for line in page.splitlines():
            match = PROFILE.match(' '.join(line.split()))
            if not match:
                continue
            family, given = match.groups()
            surname = indexed.get((given + ' ' + family).casefold())
            if not surname or surname.casefold() != family.casefold():
                continue
            tokens = [(surname, 'family')]
            tokens.extend((word, 'given') for word in given.split())
            for spelling, kind in tokens:
                if len(spelling) < 3 or not SPELLING.fullmatch(spelling):
                    continue
                if spelling.casefold() in HOLD:
                    continue
                evidence.setdefault((spelling, kind), f'{URL}#page={number}')
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('candidates', type=Path)
    parser.add_argument("--check", action="store_true", help="Validate the register's NUC citations")
    args = parser.parse_args()
    with args.candidates.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    matches = corroborate(args.pdf)
    if args.check:
        count = 0
        for row in rows:
            for side in ("a", "b"):
                source = row["source_" + side]
                if "nuc.edu.ng/" not in source:
                    continue
                expected = matches.get((row["name"], row["kind_" + side]))
                if source != expected:
                    raise SystemExit(f"Unmatched NUC page or role for {row['name']}")
                count += 1
        if not count:
            raise SystemExit("No NUC citations in this file")
        print(f"Matched {count} NUC citations in both the directory and index.")
        return
    wanted = {r["name"].casefold() for r in rows}
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['name', 'kind', 'source'])
    for (spelling, kind), source in sorted(matches.items()):
        if spelling.casefold() in wanted:
            writer.writerow([spelling, kind, source])


if __name__ == '__main__':
    main()
