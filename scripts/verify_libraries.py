"""Recheck exact AfriNames spellings and roles in Nigerian-linked library authority records."""

import argparse
import csv
import io
import re
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

LIBRARIES = {
    "d-nb.info": (
        "https://sparql.dnb.de/api/gnd",
        """PREFIX gnd: <https://d-nb.info/standards/elementset/gnd#>
SELECT DISTINCT ?source ?first ?last WHERE {
  ?source gnd:geographicAreaCode <https://d-nb.info/standards/vocab/gnd/geographic-area-code#XC-NG> ;
          gnd:preferredNameEntityForThePerson ?name .
  ?name gnd:forename ?first ; gnd:surname ?last .
  FILTER NOT EXISTS {
    ?source gnd:geographicAreaCode ?other .
    FILTER (?other != <https://d-nb.info/standards/vocab/gnd/geographic-area-code#XC-NG>)
  }
}
LIMIT 40000""",
    ),
    "www.idref.fr": (
        "https://data.idref.fr/sparql",
        """PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT DISTINCT ?source ?first ?last WHERE {
 ?source <http://dbpedia.org/ontology/citizenship> <http://sws.geonames.org/2328926/> ;
         foaf:givenName ?first ; foaf:familyName ?last .
}
LIMIT 40000""",
    ),
    "data.bnf.fr": (
        "https://data.bnf.fr/sparql",
        """PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT DISTINCT ?source ?first ?last WHERE {
  ?person <http://rdvocab.info/ElementsGr2/countryAssociatedWithThePerson> <http://id.loc.gov/vocabulary/countries/nr> ;
     foaf:page ?source ; foaf:givenName ?first ; foaf:familyName ?last .
}
LIMIT 40000""",
    ),
}


def records(domain, wanted):
    endpoint, query = LIBRARIES[domain]
    # The full BnF catalogue query can time out. Limit it to cited public IDs.
    if domain == "data.bnf.fr":
        urls = sorted({url for url, _, _ in wanted})
        for i in range(0, len(urls), 60):
            batch = urls[i:i + 60]
            if not all(re.fullmatch(r"https://data[.]bnf[.]fr/ark:/12148/cb[0-9]{8}[0-9a-z]", url)
                       for url in batch):
                raise ValueError("Unexpected BnF identifier")
            values = " ".join("<" + url.replace("https://", "http://") + ">" for url in batch)
            restricted = query.replace("WHERE {", "WHERE { VALUES ?source { " + values + " } ")
            yield from request_records(domain, endpoint, restricted)
    else:
        yield from request_records(domain, endpoint, query)


def request_records(domain, endpoint, query):
    params = {"query": query}
    if domain != "d-nb.info":
        params["format"] = "text/csv"
    request = Request(
        endpoint + "?" + urlencode(params),
        headers={
            "Accept": "text/csv",
            "User-Agent": "AfriNames/0.1 (https://github.com/donejeh/afrinames)",
        },
    )
    with urlopen(request, timeout=90) as response:
        rows = csv.DictReader(io.TextIOWrapper(response, encoding="utf-8-sig"))
        if rows.fieldnames != ["source", "first", "last"]:
            raise ValueError(f"Unexpected format from {domain}")
        for row in rows:
            source = row["source"].replace("http://", "https://", 1)
            yield source, "given", row["first"].casefold()
            yield source, "family", row["last"].casefold()


def audit(register):
    expected = {domain: set() for domain in LIBRARIES}
    with register.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            for side, other in [("a", "b"), ("b", "a")]:
                url = row["source_" + side]
                domain = urlsplit(url).hostname
                if domain not in LIBRARIES:
                    continue
                if urlsplit(row["source_" + other]).hostname in LIBRARIES:
                    raise ValueError("Two library authority files may share the same record")
                expected[domain].add((url, row["kind_" + side], row["name"].casefold()))
    if not any(expected.values()):
        raise ValueError("No authority citations found")
    for domain, wanted in expected.items():
        if not wanted:
            continue
        count = len(wanted)
        wanted.difference_update(records(domain, wanted))
        if wanted:
            raise ValueError(f"{domain} missing or mismatched records: {sorted(wanted)[:5]}")
        print(f"Matched {count} spelling and role citations from {domain}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    audit(parser.parse_args().register)
