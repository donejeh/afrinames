"""Build AfriNames from the checked-in Nigerian evidence register, offline."""

import argparse
import csv
import io
import json
import re
import unicodedata as ud
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .verify_names import TABLES
else:
    from verify_names import TABLES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "ng"
OUTPUT = ROOT / "dictionaries"
TARGET = 100_000
BOOK = "OOoUserDict1\nlang: <none>\ntype: positive\n---\n"
VERIFIED = ["name", "kind_a", "source_a", "kind_b", "source_b", "doi_a"]
KINDS = ("given", "family", "both")
WIKI = "www.wikidata.org"
PUBMED = "pubmed.ncbi.nlm.nih.gov"
DOI = "doi.org"
INEC = "www.inecnigeria.org"
NUC = "www.nuc.edu.ng"
DOI_PATTERN = r"10\.[0-9]{4,9}/[-._:a-z0-9/]+"


DATACITE = "api.datacite.org"
ORCID = "orcid.org"
PUBLICATIONS = {PUBMED, DOI, DATACITE}
NBN = "nigeriareposit.nln.gov.ng"
LIBRARIES = {NBN, "d-nb.info", "www.idref.fr", "data.bnf.fr"}
BYLINES = {"www.ajol.info", "doaj.org", "openalex.org"}
TABLE_ROLES = {url: role for url, role, _ in TABLES.values()}
STATISTICS = {urlsplit(url).hostname for url in TABLE_ROLES}
with Path(__file__).with_name("inec_editions.csv").open(encoding="utf-8", newline="") as stream:
    INEC_PAGES = {r["url"]: int(r["pages"]) for r in csv.DictReader(stream)}


def collision_key(name):
    """Conservative review key only. Never export this in place of the spelling."""
    decomposed = ud.normalize("NFKD", name.casefold())
    return "".join(c for c in decomposed if c.isalpha() and c not in "ʻʼ")


def check_name(name):
    if not name or name != ud.normalize("NFC", name) or not name[0].isupper() or name.isupper():
        raise ValueError(f"Expected a capitalised NFC spelling, got {name!r}")
    for part in re.split("[-'’]", name):
        if not part or not part[0].isalpha() or not all(
                (c.isalpha() and "LATIN" in ud.name(c, "")) or ud.category(c) == "Mn"
                for c in part):
            raise ValueError(f"Expected one spelling, got {name!r}")


def source_host(url):
    parsed = urlsplit(url)
    host = parsed.hostname
    if (parsed.scheme != "https" or not host or "." not in host or parsed.netloc != host
            or not parsed.path.strip("/") or any(c.isspace() for c in url)):
        raise ValueError("Supply a direct public HTTPS evidence URL")
    patterns = {
        WIKI: r"/wiki/Q[1-9][0-9]*",
        PUBMED: r"/[1-9][0-9]*/",
        DOI: "/" + DOI_PATTERN,
        DATACITE: "/dois/" + DOI_PATTERN,
        ORCID: r"/[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]",
        "www.ajol.info": r"/index[.]php/[a-zA-Z0-9_-]+/article/view/[1-9][0-9]*",
        "doaj.org": r"/article/[a-f0-9]{32}",
        "openalex.org": r"/W[1-9][0-9]*",
        "d-nb.info": r"/gnd/[0-9]+[0-9X]",
        "www.idref.fr": r"/[0-9]{8}[0-9X]/id",
        "data.bnf.fr": r"/ark:/12148/cb[0-9]{8}[0-9a-z]",
    }
    if host in patterns and (parsed.query or parsed.fragment or
                             not re.fullmatch(patterns[host], parsed.path)):
        raise ValueError(f"Invalid evidence identifier on {host}")
    resource = url.partition("#")[0]
    if host == NBN and not re.fullmatch(
            r"https://nigeriareposit[.]nln[.]gov[.]ng/server/api/core/bitstreams/"
            r"[a-f0-9-]{36}/content#page=[1-9][0-9]*", url):
        raise ValueError("Include the physical bibliography page")
    if resource in INEC_PAGES:
        if (not re.fullmatch(r"page=[1-9][0-9]*", parsed.fragment)
                or int(parsed.fragment[5:]) > INEC_PAGES[resource]):
            raise ValueError("Use an existing physical candidate list page")
        return INEC  # The commission and mirrors of its PDFs are one source.
    if host == "inecnigeria.org":
        raise ValueError("Unrecognised supplemental INEC edition")
    if host in STATISTICS:
        if resource not in TABLE_ROLES or not re.fullmatch(
                r"(?:[A-Za-z0-9_]+!A[1-9][0-9]*|(?:[a-zA-Z0-9_-]+[.]csv:)?row=[1-9][0-9]*)",
                parsed.fragment):
            raise ValueError("Use an aggregate table and its exact cell or row")
    return host


def validate_pair(row):
    a, b = row["kind_a"], row["kind_b"]
    if a not in KINDS[:2] or b not in (*KINDS[:2], "usage"):
        raise ValueError("Each reference needs a valid role")
    first, second = (source_host(row[k]) for k in ("source_a", "source_b"))
    domains = {h.removeprefix("www.") for h in (first, second)}
    if len(domains) < 2 or any(h.endswith("." + other) for h in domains for other in domains):
        raise ValueError("Two independent sources are required")
    pair = {first, second}
    if pair <= LIBRARIES or pair <= STATISTICS or (pair <= PUBLICATIONS and pair != {PUBMED, DOI}):
        raise ValueError("These sources can describe the same underlying record")
    if pair & STATISTICS:
        if NBN in pair or not pair & (PUBLICATIONS | LIBRARIES | {WIKI, INEC, NUC, ORCID}):
            raise ValueError("Statistics require a separate Nigerian usage citation")
        if b not in (a, "usage"):
            raise ValueError("An aggregate citation must agree with the documented role")
    for host, role, url in ((first, a, row["source_a"]), (second, b, row["source_b"])):
        if host in STATISTICS and TABLE_ROLES[url.partition("#")[0]] != role:
            raise ValueError("Use the role documented in the name table")
        if host in BYLINES | {ORCID} and role != "usage":
            raise ValueError("Unstructured names support spelling only")
        if host in LIBRARIES and role == "usage":
            raise ValueError("Use the catalogued name field")
        if host in PUBLICATIONS and role == "usage":
            raise ValueError("Use the credited author field for publications")
        if host in (INEC, NUC):
            if not re.fullmatch(r"https://[^?#]+[.]pdf#page=[1-9][0-9]*", url):
                raise ValueError("Cite the physical PDF page for this record")
            if host == INEC and role != "usage":
                raise ValueError("Candidate lists support spelling only")
    if {first, second} == {PUBMED, DOI}:
        if first != PUBMED or a != b or not re.fullmatch(DOI_PATTERN, row["doi_a"]):
            raise ValueError("Use PubMed first, its DOI, and a second work in the same role")
        doi_b = urlsplit(row["source_b"]).path[1:]
        if row["doi_a"].split("/")[0] == doi_b.split("/")[0]:
            raise ValueError("The publications must have distinct DOI registrant prefixes")
        method = "two-publications"
    elif first == PUBMED and second in BYLINES:
        if not re.fullmatch(DOI_PATTERN, row["doi_a"]):
            raise ValueError("Supply the primary PubMed DOI for byline comparisons")
        method = "journal-byline-and-reference"
    elif row["doi_a"]:
        raise ValueError("Only paired publications need doi_a")
    elif pair & STATISTICS:
        method = "name-statistics-and-record"
    elif pair & LIBRARIES:
        method = "library-and-reference"
    elif second in BYLINES:
        method = "journal-byline-and-reference"
    elif first in PUBLICATIONS and (second in (INEC, NUC, ORCID) or (second == WIKI and b == "usage")):
        method = "publication-and-record"
    elif first == NUC and (second in (INEC, ORCID) or (second == WIKI and b == "usage")):
        method = "directory-and-record"
    elif WIKI in (first, second):
        method = "wikidata-and-reference"
    else:
        method = "individual-references"
    kind = a if b == "usage" or a == b else "both"
    return kind, method


def records(path, columns, seen):
    """Reserve one spelling across roles, previous candidates and review holds."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != columns:
            raise ValueError(f"Unexpected header in {path}")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("Incorrect column count")
                name = row["name"]
                check_name(name)
                key = collision_key(name)
                if key in seen:
                    raise ValueError(f"Duplicate spelling {name!r} conflicts with {seen[key]}")
                seen[key] = f"{name!r} in {path.name}:{reader.line_num}"
                if columns == VERIFIED:
                    if len(key) < 3:
                        raise ValueError("Check possible initials before including short spellings")
                    row["kind"], row["evidence"] = validate_pair(row)
                elif "reason" in row:
                    if not row["reason"].strip():
                        raise ValueError("A hold needs a reason")
                elif row["stage"] not in ("preview", "candidate") or source_host(row["source"]) != WIKI:
                    raise ValueError("Invalid Wikidata review record")
            except ValueError as exc:
                raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
            yield row


def collect(data):
    seen = {}
    holds = list(records(data / "hold.csv", ["name", "reason"], seen))
    pending = list(records(data / "pending.csv", ["name", "source", "stage"], seen))
    entries = sorted(records(data / "verified.csv", VERIFIED, seen),
                     key=lambda row: row["name"].casefold())
    if not entries:
        raise ValueError("No verified spellings")
    kinds = Counter(row["kind"] for row in entries)
    methods = Counter(row["evidence"] for row in entries)
    return entries, {
        "country": "NG",
        "target": TARGET,
        "included": len(entries),
        "verified": len(entries),
        "given": kinds["given"],
        "family": kinds["family"],
        "both": kinds["both"],
        "methods": dict(sorted(methods.items())),
        "pending": len(pending),
        "pending_from_preview": sum(row["stage"] == "preview" for row in pending),
        "on_hold": len(holds),
    }


def as_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def render(data=DATA):
    entries, stats = collect(data)
    names = [row["name"] for row in entries]
    text = "".join(n + "\n" for n in names)
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["name", "country", "kind", "evidence", "source_a", "source_b", "doi_a"])
    for row in entries:
        writer.writerow([row["name"], "NG", row["kind"], row["evidence"],
                         row["source_a"], row["source_b"], row["doi_a"]])
    result = {
        "AfriNames-NG-Word.dic": b"\xff\xfe" + text.replace("\n", "\r\n").encode("utf-16-le"),
        "AfriNames-NG-LibreOffice.dic": (BOOK + text).encode("utf-8"),
        "AfriNames-NG.txt": text.encode("utf-8"),
        "AfriNames-NG.json": as_json(names),
        "AfriNames-NG.csv": table.getvalue().encode("utf-8"),
        "stats.json": as_json(stats),
    }
    for kind in KINDS:
        group = "".join(r["name"] + "\n" for r in entries if r["kind"] == kind)
        result[f"AfriNames-NG-{kind.title()}.txt"] = group.encode("utf-8")
    return result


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
