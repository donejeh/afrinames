"""Download aggregate Wikidata evidence for review. Requires Python 3.9+."""
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from extract import records, count_tokens

ROOT = Path(__file__).resolve().parent


def query(sparql):
    args = urlencode({"query": sparql, "format": "json"})
    req = Request("https://query.wikidata.org/sparql?" + args,
                  headers={"User-Agent": "AfriNames/0.1 (https://github.com/donejeh/afrinames)"})
    with urlopen(req, timeout=90) as response:
        result = json.load(response)
    if not result["results"]["bindings"]:
        raise ValueError("Query returned no data")
    time.sleep(1)
    return result


def fetch(target):
    target.mkdir(parents=True, exist_ok=False)
    for name in ("primary", "indigenous", "native"):
        result = query((ROOT / (name + ".rq")).read_text(encoding="utf-8"))
        (target / (name + ".json")).write_text(json.dumps(result), encoding="utf-8")
    # Only retain aggregate counts. Never write the label response to disk.
    labels = query((ROOT / "evidence.rq").read_text(encoding="utf-8"))
    counts = count_tokens(labels)
    (target / "counts.json").write_text(json.dumps(counts, sort_keys=True), encoding="utf-8")
    items = sorted({row["item"].rsplit("/", 1)[-1] for row in records(target / "primary.json")})
    if not items or not all(re.fullmatch(r"Q[0-9]+", item) for item in items):
        raise ValueError("Expected Wikidata item identifiers")
    rows = []
    for index in range(0, len(items), 380):
        ids = " ".join("wd:" + item for item in items[index:index + 380])
        result = query("SELECT DISTINCT ?item ?type WHERE { VALUES ?item { " +
                       ids + " } ?item wdt:P31 ?type . }")
        rows.extend(result["results"]["bindings"])
    (target / "batched.json").write_text(
        json.dumps({"results": {"bindings": rows}}), encoding="utf-8"
    )


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
