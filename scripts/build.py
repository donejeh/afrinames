"""Build the Nigerian spelling dictionaries from the checked-in evidence, offline."""

import argparse
import csv
import io
import json
import re
import unicodedata as ud
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "ng"
OUTPUT = ROOT / "dictionaries"
TARGET = 100_000
BOOK = "OOoUserDict1\nlang: <none>\ntype: positive\n---\n"
BASE = ["name", "kind", "source"]
WIKI = BASE + ["linked", "languages", "appearances"]


def check_name(name):
    """Keep dots and tones. A Word entry must occupy a single line."""
    if not name or name != ud.normalize("NFC", name) or not name[0].isupper() or name.isupper():
        raise ValueError(f"Expected a capitalised NFC spelling, got {name!r}")
    for part in re.split("[-'’]", name):
        if not part or not part[0].isalpha() or not all(
                c.isalpha() or ud.category(c) == "Mn" for c in part):
            raise ValueError(f"Expected a single spelling, got {name!r}")


def rows(path, columns):
    seen = set()
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != columns:
            raise ValueError(f"Unexpected header in {path}")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("Incorrect column count")
                check_name(row["name"])
                if row["kind"] not in ("given", "family"):
                    raise ValueError("Unknown name type")
                source = urlsplit(row["source"])
                if source.scheme != "https" or not source.hostname or source.username:
                    raise ValueError("Missing public HTTPS evidence")
                key = tuple(row[field] for field in BASE)
                if key in seen:
                    raise ValueError(f"Duplicate evidence {key}")
                seen.add(key)
                if columns == WIKI:
                    if not re.fullmatch(r"https://www\.wikidata\.org/wiki/Q[1-9][0-9]*", row["source"]):
                        raise ValueError("Expected a Wikidata item")
                    if row["languages"] and not re.fullmatch(r"[a-z]{3}( [a-z]{3})*", row["languages"]):
                        raise ValueError("Expected space-separated language codes")
                    if not all(re.fullmatch(r"[0-9]+", row[k]) for k in ("linked", "appearances")):
                        raise ValueError("Invalid evidence counts")
                    if not int(row["linked"]) and not row["languages"]:
                        raise ValueError("No name property or language association")
            except ValueError as exc:
                raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
            yield row


def collect(data):
    roles = defaultdict(set)
    reviewed, candidates = set(), set()
    counts = {}
    holds = set()
    with (data / "hold.csv").open(encoding="utf-8", newline="") as file:
        for note in csv.DictReader(file):
            check_name(note["name"])
            if not note["reason"].strip():
                raise ValueError("A hold needs a review reason")
            holds.add(note["name"])
    for row in rows(data / "wikidata.csv", WIKI):
        name = row["name"]
        appearances = int(row["appearances"])
        if counts.setdefault(name, appearances) != appearances or int(row["linked"]) > appearances:
            raise ValueError(f"Inconsistent usage counts for {name}")
        candidates.add(name)
        # The name item supplies the role. Two distinct person labels must
        # contain the spelling. Both checks use Wikidata, a single source.
        if name not in holds and len(name) >= 3 and appearances >= 2:
            roles[name].add(row["kind"])
    for row in rows(data / "reviewed.csv", BASE):
        name = row["name"]
        roles[name].add(row["kind"])
        reviewed.add(name)
    if holds & reviewed or holds - candidates:
        raise ValueError("Resolve conflicting or obsolete holds before building")
    if not roles or len({n.casefold() for n in roles}) != len(roles):
        raise ValueError("Empty list or conflicting capitalisations")
    names = sorted(roles, key=str.casefold)
    stats = {
        "country": "NG",
        "target": TARGET,
        "included": len(names),
        "given": sum("given" in roles[n] for n in names),
        "family": sum("family" in roles[n] for n in names),
        "both": sum(len(roles[n]) == 2 for n in names),
        "individually_sourced": len(reviewed),
        "wikidata_only": len(names) - len(reviewed),
        "held_out": len(candidates - set(names)),
    }
    return names, roles, reviewed, stats


def as_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def render(data=DATA):
    names, roles, reviewed, stats = collect(data)
    text = "".join(n + "\n" for n in names)
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["name", "country", "kind", "evidence"])
    for name in names:
        kind = "both" if len(roles[name]) == 2 else next(iter(roles[name]))
        writer.writerow([name, "NG", kind, "individual" if name in reviewed else "wikidata"])
    return {
        "AfriNames-NG-Word.dic": b"\xff\xfe" + text.replace("\n", "\r\n").encode("utf-16-le"),
        "AfriNames-NG-LibreOffice.dic": (BOOK + text).encode("utf-8"),
        "AfriNames-NG.txt": text.encode("utf-8"),
        "AfriNames-NG-Given.txt": "".join(n + "\n" for n in names if "given" in roles[n]).encode(),
        "AfriNames-NG-Family.txt": "".join(n + "\n" for n in names if "family" in roles[n]).encode(),
        "AfriNames-NG.json": as_json(names),
        "AfriNames-NG.csv": table.getvalue().encode("utf-8"),
        "stats.json": as_json(stats),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check committed files without writing")
    args = parser.parse_args()
    files = render()
    if args.check:
        stale = [name for name, body in files.items()
                 if not (OUTPUT / name).is_file() or (OUTPUT / name).read_bytes() != body]
        if stale:
            raise SystemExit("Rebuild with python3 scripts/build.py. Out of date: " + ", ".join(stale))
    else:
        OUTPUT.mkdir(exist_ok=True)
        for name, body in files.items():
            (OUTPUT / name).write_bytes(body)
    print(files["stats.json"].decode("utf-8"), end="")


if __name__ == "__main__":
    main()
