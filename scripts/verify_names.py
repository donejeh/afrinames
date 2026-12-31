"""Check individual AfriNames citations against public aggregate tables.
Only the spelling field is checked. No population counts enter the dictionary.
Usage: python3 verify_names.py register.csv directory-of-downloaded-tables
"""

import argparse
import csv
import hashlib
import io
import re
import unicodedata
import xml.etree.ElementTree as et
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

BASE = "https://www2.census.gov/topics/genealogy/"
ONS = (
    "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/"
    "birthsdeathsandmarriages/livebirths/datasets/babynamesinenglandandwalesfrom1996/"
    "1996to2025/babynames1996to2025.xlsx"
)
TABLES = {
    "ons.xlsx": (ONS, "given", "bf7b10486ab20d0b32e4bc87385112f4555210f61e34eaac3574a0d8a658c0d4"),
    "first.xlsx": (
        BASE + "2020surnames/Names2020_FirstNames_Sex.xlsx",
        "given",
        "b763374b9b0ea4a9496f8563721312e8572e5a45136d34244db9ffba666c3326",
    ),
    "last.xlsx": (
        BASE + "2020surnames/Names2020_LastNames_RaceHispanic.xlsx",
        "family",
        "2e773c7edd934bb340b09be46e5d991b74a65cd63f547c94f80b6e233db462b3",
    ),
    "last2010.zip": (
        BASE + "2010surnames/names.zip",
        "family",
        "117c41cb4668727b7627b2845b6df3f83eb2a22a1813f42c0ff4bdcab86de135",
    ),
    "ssa.csv": (
        (
            "https://huggingface.co/datasets/nkrishnaswami/us-ssa-baby-names-national/"
            "resolve/b10af862de8b3bb8d315b2e11d1a334813b3ed8d/names_ranks_counts.csv"
        ),
        "given",
        "dd977bb365a903fa88feae135013f65dacb59eeb3a9995e06442a48bca3a443c",
    ),
    "can.zip": (
        "https://www150.statcan.gc.ca/n1/tbl/csv/17100147-eng.zip",
        "given",
        "c2c4a0b9c40c1116bf4229b97ae0680af4ffdd3721834533c31d4145ed56f420",
    ),
    "fr.zip": (
        "https://www.insee.fr/fr/statistiques/fichier/8894961/prenoms-2024-liste_csv.zip",
        "given",
        "9f40ff9476287c3d7e9fe6f3854bc438f02645e621479d34b81bd8f0f425b676",
    ),
    "patronymes.csv": (
        (
            "https://static.data.gouv.fr/resources/liste-de-prenoms-et-patronymes/"
            "20181014-162921/patronymes.csv"
        ),
        "family",
        "8f754a11430dedda1b59a086021c1b614b7020efd46968dcb802e5dc24b37f05",
    ),
    "prenom.csv": (
        (
            "https://static.data.gouv.fr/resources/liste-de-prenoms-et-patronymes/"
            "20181014-162752/prenom.csv"
        ),
        "given",
        "8df870364dd09c1bef164bc971d296b5f9c8b502c919993daf8c515c9097ed35",
    ),
}
CELL = re.compile(rb'<c r="A(\d+)"[^>]* t="s"><v>(\d+)</v></c>')


def spellings(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != TABLES[path.name][2]:
        raise ValueError("Unexpected download for " + path.name)
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            next(rows)
            for i, row in enumerate(rows, 2):
                if path.name == "ssa.csv":
                    if len(row[0]) >= 15:  # SSA can truncate these
                        continue
                elif not row[1].isdecimal() or int(row[1]) < 5:
                    continue
                yield row[0], f"row={i}"
        return
    with ZipFile(path) as book:
        if path.name in ("can.zip", "fr.zip"):
            can = path.name == "can.zip"
            field = "17100147.csv" if can else "prenoms-2024-liste.csv"
            with book.open(field) as member:
                rows = csv.reader(
                    io.TextIOWrapper(member, encoding="utf-8-sig"), delimiter="," if can else ";"
                )
                next(rows)
                for i, row in enumerate(rows, 2):
                    if can and (
                        row[5] != "Frequency" or not row[12].isdecimal() or int(row[12]) < 5
                    ):
                        continue
                    yield row[4] if can else row[1], f"{field}:row={i}"
            return
        if path.name == "last2010.zip":
            with book.open("Names_2010Census.csv") as member:
                rows = csv.DictReader(io.TextIOWrapper(member, encoding="utf-8-sig"))
                for i, row in enumerate(rows, 2):
                    yield row["name"], f"Names_2010Census.csv:row={i}"
            return
        strings = ["".join(s.itertext()) for s in et.fromstring(book.read("xl/sharedStrings.xml"))]
        sheets = (
            [(4, "Table_1", 6), (5, "Table_2", 6)]
            if path.name == "ons.xlsx"
            else [(1, "Sheet1", 4)]
        )
        for number, sheet, start in sheets:
            data = book.read(f"xl/worksheets/sheet{number}.xml")
            for match in CELL.finditer(data):
                i, sid = map(int, match.groups())
                if i >= start:
                    yield strings[sid], f"{sheet}!A{i}"


def exact(value):
    return unicodedata.normalize("NFC", value).casefold()


def audit(register, folder):
    expected = {url: {} for url, _, _ in TABLES.values()}
    domains = {urlsplit(url).hostname for url in expected}
    count = 0
    with register.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            for side in ("a", "b"):
                url, _, location = row["source_" + side].partition("#")
                if url not in expected:
                    continue
                other = row["source_b" if side == "a" else "source_a"]
                if urlsplit(other).hostname in domains:
                    raise ValueError("Need an independent Nigerian reference")
                if not location or location in expected[url]:
                    raise ValueError("Missing or duplicate table location")
                expected[url][location] = (exact(row["name"]), row["kind_" + side])
                count += 1
    if not count:
        raise ValueError("No aggregate name citations")
    for filename, (url, kind, _) in TABLES.items():
        wanted = expected[url]
        if not wanted:
            continue
        for spelling, location in spellings(folder / filename):
            if wanted.get(location) == (exact(spelling), kind):
                del wanted[location]
                if not wanted:
                    break
        if wanted:
            raise ValueError(f"{filename} has mismatched citations at {list(wanted)[:5]}")
    print(f"Matched {count} exact name and role references in aggregate statistics.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    audit(args.register, args.folder)
