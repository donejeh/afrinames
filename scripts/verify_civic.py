"""Verify INEC references in the register against the cited PDF page and name column.

python3 scripts/verify_civic.py data/ng/verified.csv state.pdf federal.pdf --extra-dir tmp --fetch
The local state and federal files are the 2023 editions. Extra editions are optional
unless cited. Only --fetch downloads missing supplements. Requires pdftotext.
"""

import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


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


def historical(page):
    header = {w:x for x,y,z,w in page if 206 <= y <= 211}
    if not {"S/N", "NAME", "CANDIDATE", "PARTY", "GENDER"}.issubset(header):
        return
    name, party, gender = header["NAME"], header["PARTY"], header["GENDER"]
    if not ((abs(name - 276) < .7 and abs(party - 474.6) < .7) or
            (abs(name - 256.4) < .7 and abs(party - 422.9) < .7)):
        return
    starts = sorted(y for x, y, z, w in page if x < 48 and w.isdigit() and 219 < y < 565)
    for top, bottom in zip(starts, starts[1:] + [565]):
        row = [(x,y,z,w) for x,y,z,w in page if top - 4 <= y < bottom - 4]
        if not any(abs(x - party) < 1 and re.fullmatch(r"[A-Z]{1,6}", w) for x,y,z,w in row):
            continue
        if not any(gender < x < gender + 28 and w in {"M", "F"} for x,y,z,w in row):
            continue
        field = [(x,y,z,w) for x,y,z,w in row if x > name - 1 and z < party - 1.5]
        if not 2 <= len(field) <= 6 or not any(abs(x-name) < 1 and abs(y-top) < 4 for x,y,z,w in field):
            continue
        if any(w.startswith("-") or w.endswith("-") for x,y,z,w in field):
            continue
        yield [w for x,y,z,w in field if w not in SKIP and len(w) >= 3 and
               re.fullmatch("[A-Z]{2,}(?:[-'’][A-Z]{2,})*", w)]


def centred(page):
    # Restrict extraction to the column headed NAME OF CANDIDATE, sometimes
    # split over two lines. Check each line against the column centre.
    heading = next((y for x, y, z, w in page if w == "SN" and y < 220), None)
    if heading is None:
        return
    header = {w: (x, z) for x, y, z, w in page if abs(y - heading) < .1}
    if not {"SN", "NAME", "PARTY", "GENDER"}.issubset(header):
        return
    if "CANDIDATE" in header:
        centre = (header["NAME"][0] + header["CANDIDATE"][1]) / 2
    else:
        second = [((x + z) / 2) for x, y, z, w in page
                  if w == "CANDIDATE" and 14.6 < y - heading < 15]
        if len(second) != 1 or "OF" not in header:
            return
        centre = second[0]
        if abs((header["NAME"][0] + header["OF"][1]) / 2 - centre) > .1:
            return
    serial = sum(header["SN"]) / 2
    party = sum(header["PARTY"]) / 2
    gender = sum(header["GENDER"]) / 2
    right = header["PARTY"][0] - 3
    left = 2 * centre - right
    starts = sorted(y for x, y, z, w in page
                    if abs((x + z) / 2 - serial) < .1 and w.isdigit() and heading + 6 < y < 550)
    for top, bottom in zip(starts, starts[1:] + [550]):
        row = [(x, y, z, w) for x, y, z, w in page if top - .1 <= y < bottom - .1]
        if not any(abs((x + z) / 2 - party) < .1 and re.fullmatch("[A-Z]{1,6}", w) and abs(y - top) < .1
                   for x, y, z, w in row):
            continue
        # A governor and deputy share one serial number. Split their fields
        # at the adjacent column's individual row markers.
        boundaries = sorted(y for x, y, z, w in row
                            if abs((x + z) / 2 - gender) < .1 and w in ("M", "F"))
        if len(boundaries) not in (1, 2) or abs(boundaries[0] - top) > 2.1:
            continue
        for start, stop in zip(boundaries, boundaries[1:] + [bottom]):
            lines = defaultdict(list)
            for x, y, z, w in row:
                if x > left and z < right and start - .1 <= y < stop - .1:
                    lines[y].append((x, z, w))
            if not lines or min(lines) - start > 15:
                continue
            if any(abs((min(t[0] for t in line) + max(t[1] for t in line)) / 2 - centre) > .3
                   for line in lines.values()):
                continue
            words = [w for line in lines.values() for _, _, w in line]
            if not 2 <= len(words) <= 6 or any(w.startswith("-") or w.endswith("-") for w in words):
                continue
            yield [w for w in words if w not in SKIP and len(w) >= 3 and
                   re.fullmatch("[A-Z]{2,}(?:[-'’][A-Z]{2,})*", w)]


def earlier(page, layout):
    # These exact editions have fixed column positions. The 2015 headings
    # appear on page two and do not repeat. Skip wrapped or unaligned lines.
    serial_min, serial_max, name, edge, marker, party = layout
    for x, top, z, token in page:
        if not (serial_min < x and z < serial_max and top > 65 and token.isdigit()):
            continue
        row = [(x, z, w) for x, y, z, w in page if abs(y - top) < 1]
        if not any(abs((x + z) / 2 - marker) < .3 and w in ("M", "F") for x, z, w in row):
            continue
        if not any(abs((x if name < 200 else (x + z) / 2) - party) < .8
                   and re.fullmatch("[A-Z]{1,6}", w) for x, z, w in row):
            continue
        field = [(x, w) for x, z, w in row if x >= name - .5 and z < edge]
        if not 2 <= len(field) <= 6 or min(x for x, _ in field) > name + 3:
            continue
        if any(w.startswith("-") or w.endswith("-") for x, w in field):
            continue
        yield [w for x, w in field if w not in SKIP and len(w) >= 3 and
               re.fullmatch("[A-Z]{2,}(?:[-'’][A-Z]{2,})*", w)]


def candidates_2015_house(page):
    return earlier(page, (55, 80, 310.3, 511, 528, 587.5))


def candidates_2015_senate(page):
    return earlier(page, (65, 82, 314.3, 523, 540.4, 593.3))


def candidates_2019_governorship(page):
    return earlier(page, (20, 39, 191.3, 368, 493.4, 370.7))


SPECIAL = {
    "naija15house.pdf": candidates_2015_house,
    "naija15senate.pdf": candidates_2015_senate,
    "gov19daily.pdf": candidates_2019_governorship,
}


def supplements():
    editions = {}
    with Path(__file__).with_name("inec_editions.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            url, filename = row["url"], row["filename"]
            if not url.startswith(("https://inecnigeria.org/documents/",
                                   "https://naijalog.com/wp-content/uploads/2015/03/",
                                   "https://dailypost.ng/wp-content/uploads/2019/01/",
                                   "https://theeagleonline.com.ng/wp-content/uploads/2019/01/")):
                raise ValueError(f"Unexpected candidate list URL {url}")
            if not re.fullmatch(r"[a-z0-9]+[.]pdf", filename) or row["year"] not in {"2015", "2019", "2027"}:
                raise ValueError(f"Unknown edition {filename}")
            EDITIONS[url] = (row["sha256"], int(row["pages"]))
            if row["year"] == "2015" and filename not in SPECIAL:
                raise ValueError(f"Unknown 2015 file {filename}")
            parser = SPECIAL.get(filename, historical if row["year"] == "2019" else centred)
            editions[url] = (filename, parser)
    return editions


def fetch_missing(path, url):
    path.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": "AfriNames (https://github.com/donejeh/afrinames)"})
    time.sleep(1)
    with urlopen(request, timeout=90) as response:
        data = response.read(20_000_000)
    if hashlib.sha256(data).hexdigest() != EDITIONS[url][0]:
        raise ValueError(f"Unexpected edition at {url}")
    with path.open("xb") as out:
        out.write(data)


def check(register, state, federal, extra_dir=None, fetch=False):
    extra = supplements()
    refs = defaultdict(lambda: defaultdict(set))
    count = 0
    with register.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            for side in ("a", "b"):
                link = row["source_" + side]
                url, _, page = link.partition("#page=")
                if url not in EDITIONS and urlsplit(url).hostname not in ("www.inecnigeria.org", "inecnigeria.org"):
                    continue
                if url not in EDITIONS or not page.isdigit() or row["kind_" + side] != "usage":
                    raise ValueError(f"Unexpected INEC reference for {row['name']}")
                refs[url][int(page)].add(row["name"].upper())
                count += 1
    if not count:
        raise SystemExit("No INEC references in this register")
    errors = []
    for url, wanted in refs.items():
        if url in (STATE, FEDERAL):
            pdf = state if url == STATE else federal
            missing = check_pages(pdf, url, wanted)
        else:
            if not extra_dir:
                raise SystemExit("Supply --extra-dir for 2015, 2019 and 2027 editions listed in inec_editions.csv")
            filename, fields = extra[url]
            pdf = extra_dir / filename
            if fetch and not pdf.exists():
                fetch_missing(pdf, url)
            for number, page in pages(pdf, url):
                if number in wanted:
                    for tokens in fields(page):
                        wanted[number].difference_update(tokens)
            missing = [(n, word) for n, words in wanted.items() for word in sorted(words)]
        errors.extend(f"{word} on {pdf.name} page {n}" for n, word in missing)
    if errors:
        raise SystemExit("Missing from the cited name column: " + ", ".join(errors))
    print(f"Matched {count} INEC spelling citations in the correct name columns and physical pages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("register", "state", "federal"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--extra-dir", type=Path, help="Local 2015, 2019 and 2027 editions")
    parser.add_argument("--fetch", action="store_true", help="Download missing cited supplements")
    args = parser.parse_args()
    check(args.register, args.state, args.federal, args.extra_dir, args.fetch)
