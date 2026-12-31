"""Compare primary article DOIs to secondary journal bylines in online audits."""
import re


def prefix(value):
    match = re.search(r"10[.][0-9]{4,9}/", value.lower())
    return match.group() if match else ""


def primary_prefix(row):
    if row["source_a"].startswith(("https://doi.org/", "https://api.datacite.org/dois/")):
        return prefix(row["source_a"])
    if row["source_a"].startswith("https://pubmed.ncbi.nlm.nih.gov/"):
        if not prefix(row["doi_a"]):
            raise ValueError("Missing primary DOI for " + row["name"])
        return prefix(row["doi_a"])
    return ""
