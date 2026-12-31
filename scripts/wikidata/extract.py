"""Extract candidates from an explicit local snapshot of Wikidata query results."""
import csv
import json
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

FAMILY = {"Q101352"}
GIVEN = {"Q202444", "Q12308941", "Q11879590", "Q3409032"}
ROLES = {"given": GIVEN, "family": FAMILY}


def role(row):
    name_class = row["type"].rsplit("/", 1)[-1]
    return next((k for k, classes in ROLES.items() if name_class in classes), None)


def records(path):
    for result in json.loads(path.read_text(encoding="utf-8"))["results"]["bindings"]:
        yield {k: col["value"] for k, col in result.items()}


def candidate(row):
    name = unicodedata.normalize("NFC", row["label"])
    if not name or not name[0].isupper() or name.isupper():
        return None
    parts = name.replace("’", "'").replace("-", "'").split("'")
    if any(not p or not p[0].isalpha() for p in parts):
        return None
    if any(not (c.isalpha() and "LATIN" in unicodedata.name(c, "") or
                unicodedata.category(c) == "Mn") for part in parts for c in part):
        return None
    item = row["item"].rsplit("/", 1)[-1]
    if not item.startswith("Q") or not item[1:].isdecimal():
        raise ValueError(item)
    return name, "https://www.wikidata.org/wiki/" + item


def count_tokens(result):
    # Count people once per exact spelling, including hyphens and accents.
    seen = set()
    counts = Counter()
    for row in result["results"]["bindings"]:
        person = row["person"]["value"]
        if person in seen:
            continue
        seen.add(person)
        counts.update(set(unicodedata.normalize("NFC", row["label"]["value"]).split()))
    return counts


def fold_marks(name):
    """Compare related labels only. This value never becomes an entry."""
    return "".join(c for c in unicodedata.normalize("NFD", name)
                   if unicodedata.category(c) != "Mn")


def extract(snapshot, target):
    roles = defaultdict(set)
    for row in records(snapshot / "batched.json"):
        roles[row["item"]].add(role(row))
    counts = json.loads((snapshot / "counts.json").read_text(encoding="utf-8"))
    links = {}
    languages = defaultdict(set)
    for row in records(snapshot / "primary.json"):
        pair = candidate(row)
        if pair and row["kind"] in roles[row["item"]]:
            key = (pair[0], row["kind"], pair[1])
            links[key] = int(row["uses"])
    for row in records(snapshot / "indigenous.json"):
        pair, kind = candidate(row), role(row)
        if pair and kind:
            languages[pair[0], kind, pair[1]].add(row["language"])
    known = {key[0] for key in set(links) | set(languages)}
    forms = {(fold_marks(n), kind, item, lang)
             for (n, kind, item), codes in languages.items() for lang in codes}
    for row in records(snapshot / "native.json"):
        pair, kind = candidate(row), role(row)
        if not pair or not kind or pair[0] in known:
            continue
        if (fold_marks(pair[0]), kind, pair[1], row["language"]) in forms:
            languages[pair[0], kind, pair[1]].add(row["language"])
    with target.open("x", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["name", "kind", "source", "linked", "languages", "appearances"])
        for key in sorted(set(links) | set(languages)):
            writer.writerow((*key, links.get(key, 0), " ".join(sorted(languages[key])),
                             counts.get(key[0], 0)))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
