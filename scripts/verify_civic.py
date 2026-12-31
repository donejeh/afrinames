"""Audit exact spelling citations in INEC's two 2023 public candidate lists.

Run: python3 scripts/verify_civic.py data/ng/verified.csv state.pdf federal.pdf
Requires Poppler's pdftotext. No network requests or saved roster extracts.
Both documents count as one source and support spelling only.
"""

import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import re
import subprocess


STATE = ("https://www.inecnigeria.org/documents/resources/downloads/"
         "2023-GENERAL-ELECTION-FINAL-LIST-OF-CANDIDATES-FOR-STATE-ELECTIONS-"
         "GOVERNORSHIP-HOUSES-OF-ASSEMBLY.pdf")
FEDERAL = "https://www.inecnigeria.org/documents/Final-List-of-Candidates-for-National-Elections-1.pdf"
EDITIONS = {
    STATE: ("2450eb0df41d1b923ca296f4aa78c2adbaccf41e87f0f88277313504beccd8ca", 894),
    FEDERAL: ("1d74b7895f762dba1f2634f65f603949041c4aeeb8ff4204a1b352111076811e", 410),
}
WORD = re.compile(r'<word xMin="([0-9.]+)" yMin="([0-9.]+)" xMax="([0-9.]+)" '
                  r'yMax="[0-9.]+">([^<]+)</word>')
PARTIES = set("A AA AAC ADC ADP APC APGA APM APP BP LP NNPP NRM PDP PRP SDP YPP ZLP".split())
SKIP = set("""alhaji alhaja chief imam miss engr mr mrs doctor professor prof junior senior
prince princess hon honourable elder baron king queen lord dame highness esq jnr snr rev revd
reverend sir madam ambassador amb arch mallam malam mallama sheikh sheik pastor friar bishop
captain general major nurse lawyer barrister barr senator sen president name honorable chairman
candidate none gender government state house assembly senate federal school education governor
deputy waec secretary the and with his party court substitution certificate primary diploma result
absent warning national changed representative compromise fslc phd msc bsc pst lady oon alihaji
alh dr excellency justice commissioner rt dist ofr cfr hajiya hadji hajia""".upper().split())


def pages(path, url):
    digest, size = EDITIONS[url]
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Use the exact edition at {url}")
    raw = subprocess.check_output(["pdftotext", "-enc", "UTF-8", "-bbox", str(path.resolve()), "-"])
    data = raw.decode("utf-8").split("<page ")[1:]
    if len(data) != size:
        raise ValueError("Unexpected physical page count")
    for number, page in enumerate(data, 1):
        yield number, [(float(x), float(y), float(z), w) for x, y, z, w in WORD.findall(page)]


def name_tokens(page, layout):
    serial, name, party, gender, pwd = layout
    right = min(pwd, party) if party > name else pwd
    # Each serial number starts a row. Ignore headings, footers, and split rows.
    starts = sorted(y for x, y, _, w in page
                    if abs(x - serial) < 1.5 and w.isdigit() and 18 < y < 542)
    for top, bottom in zip(starts, starts[1:] + [542]):
        row = [(x, y, z, w) for x, y, z, w in page if top - .8 <= y < bottom - .8]
        # Use adjacent column positions to reject ambiguous table layouts.
        if not any(abs(x - party) < 1.5 and w in PARTIES for x, _, _, w in row):
            continue
        if not any(abs(x - gender) < 1.5 and w in ("M", "F") for x, _, _, w in row):
            continue
        field = [(x, y, w) for x, y, z, w in row if x >= name - .9 and z < right - 1]
        if not 2 <= len(field) <= 6:
            continue
        if not any(abs(x - name) < 1.5 and abs(y - top) < 1.5 for x, y, _ in field):
            continue
        if any(w.startswith("-") or w.endswith("-") for _, _, w in field):
            continue
        for _, _, word in field:
            if word in SKIP or len(word) < 3:
                continue
            if re.fullmatch("[A-Z]{2,}(?:[-'’][A-Z]{2,})*", word):
                yield word


def check_pages(path, url, wanted):
    layout = None
    for number, page in pages(path, url):
        # A continuation page can omit its header.
        header = {w: x for x, y, _, w in page if y < 42}
        if "S/N" in header:
            layout = None
            name = header.get("CANDIDATE_NAME") or (header.get("NAME") if "CANDIDATE" in header else None)
            if name and {"PARTY", "GENDER", "PWD"}.issubset(header):
                layout = (header["S/N"], name, header["PARTY"], header["GENDER"], header["PWD"])
        if number in wanted and layout:
            wanted[number].difference_update(name_tokens(page, layout))
    return [(number, word) for number, missing in wanted.items() for word in sorted(missing)]


def check(register, state, federal):
    refs = {url: defaultdict(set) for url in EDITIONS}
    count = 0
    with register.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            for side in ("a", "b"):
                link = row["source_" + side]
                if "inecnigeria.org/" not in link:
                    continue
                url, _, page = link.partition("#page=")
                if url not in refs or not page.isdigit() or row["kind_" + side] != "usage":
                    raise ValueError(f"Unexpected INEC reference for {row['name']}")
                refs[url][int(page)].add(row["name"].upper())
                count += 1
    errors = []
    for url, pdf in [(STATE, state), (FEDERAL, federal)]:
        for page, word in check_pages(pdf, url, refs[url]):
            errors.append(f"{word} on {pdf.name} page {page}")
    if errors:
        raise SystemExit("Missing from the cited name column: " + ", ".join(errors))
    if not count:
        raise SystemExit("No INEC references in this register")
    print(f"Matched {count} INEC spelling citations in the correct name columns and physical pages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("register", "state", "federal"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    check(args.register, args.state, args.federal)
