"""Recheck selected spellings in live Europe PMC and local Crossref metadata.

This optional audit makes network requests. It never saves author lists.
Run from the project root with a local Crossref cache (see docs/SOURCES.md).
"""
import argparse
import gzip
import json
import re
import time
import unicodedata as ud
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import build


def credited(authors, kind, name, med):
    """Check the author's own affiliation. Return comparison tokens in memory only."""
    for author in authors:
        if med:
            affs = author.get("authorAffiliationDetailsList", {}).get("authorAffiliation", [])
            affiliations = [a.get("affiliation", "") for a in affs]
            fields = {"given": "firstName", "family": "lastName"}
        else:
            affiliations = [a.get("name", "") for a in author.get("affiliation", [])]
            fields = {"given": "given", "family": "family"}
        if not any(re.search(r"\bNigeria\b", s, re.I) for s in affiliations):
            continue
        tokens = ud.normalize("NFC", author.get(fields[kind]) or "").split()
        if name not in tokens:
            continue
        other = fields["family" if kind == "given" else "given"]
        components = [build.collision_key(t) for t in (author.get(other) or "").split()]
        yield next((t for t in components if len(t) >= 3), "")


def european_records(pmids):
    api = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
    for i in range(0, len(pmids), 90):
        query = "SRC:MED AND EXT_ID:(" + " OR ".join(pmids[i:i + 90]) + ")"
        args = urlencode(dict(query=query, pageSize=100, resultType="core", format="json"))
        req = Request(api + args, headers={"User-Agent": "AfriNames (https://github.com/donejeh/afrinames)",
                                           "Accept-Encoding": "gzip"})
        for attempt in range(4):
            time.sleep(0.6 + 2 * attempt)
            try:
                with urlopen(req, timeout=60) as response:
                    raw = response.read()
                    if response.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                result = json.loads(raw)
                break
            except (OSError, ValueError):
                if attempt == 3:
                    raise
        for article in result["resultList"]["result"]:
            if article.get("license") in ("cc by", "cc0", "cc 0"):
                yield article["pmid"], article.get("doi", "").lower(), article["authorList"]["author"]


def crossref_records(cache):
    for page in sorted(cache.glob("page*.json.gz")):
        with gzip.open(page) as stream:
            for article in json.load(stream)["message"]["items"]:
                yield article["DOI"].lower(), article.get("author", [])


def audit(entries, cache):
    med, cross = defaultdict(list), defaultdict(list)
    for row in entries:
        for side in ("a", "b"):
            url = urlsplit(row["source_" + side])
            key = (row["name"], row["kind_" + side])
            if url.hostname == build.PUBMED:
                med[url.path.strip("/")].append((key, row["doi_a"]))
            elif url.hostname == build.DOI:
                cross[url.path[1:]].append(key)
    errors, contexts = set(), {}
    paired = {name for refs in cross.values() for name, _ in refs}
    print(f"Checking {len(med)} PubMed records and {len(cross)} Crossref records", flush=True)
    for pmid, doi, authors in european_records(sorted(med)):
        for (name, kind), expected in med.pop(pmid, []):
            tokens = set(credited(authors, kind, name, True))
            if not tokens or (expected and expected != doi):
                errors.add(name)
            if expected and name in paired:
                contexts[name] = tokens
    for doi, authors in crossref_records(cache):
        for name, kind in cross.pop(doi, []):
            tokens = set(credited(authors, kind, name, False))
            if not tokens:
                errors.add(name)
            if name in contexts and not any(x and y and x != y for x in contexts[name] for y in tokens):
                errors.add(name)
    for records in med.values():
        errors.update(key[0] for key, _ in records)
    for records in cross.values():
        errors.update(name for name, _ in records)
    if errors:
        raise SystemExit(f"Missing or inconsistent citations ({len(errors)}): " + ", ".join(sorted(errors)))
    print(f"All publication citations matched, including {len(contexts)} cross-index pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Private folder of Crossref page*.json.gz responses")
    parser.add_argument("--name", help="Limit the audit to one exact spelling with publication evidence")
    args = parser.parse_args()
    entries, _ = build.collect(build.DATA)
    if args.name:
        entries = [r for r in entries if r["name"] == args.name and
                   any(urlsplit(r[k]).hostname in (build.DOI, build.PUBMED)
                       for k in ("source_a", "source_b"))]
        if not entries:
            parser.error("No publication citation for this spelling")
    audit(entries, args.cache)
