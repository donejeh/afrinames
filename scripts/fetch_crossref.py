"""Fetch a local metadata snapshot one Crossref public REST page at a time."""

import gzip
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

ROWS = 1000
API = "https://api.crossref.org/works?"
AGENT = "AfriNames/0.1 (Nigerian spelling research; public metadata only)"


def request_page(cursor):
    url = API + urlencode(
        {
            "query.affiliation": "Nigeria",
            "filter": "has-affiliation:true,type:journal-article",
            "select": "author,DOI",
            "rows": ROWS,
            "cursor": cursor,
        }
    )
    for delay in (1.2, 8, 25):
        time.sleep(delay)
        result = subprocess.run(
            [
                "curl",
                "--compressed",
                "-sS",
                "--max-time",
                "55",
                "-A",
                AGENT,
                "-w",
                "%{response_code}",
                url,
            ],
            stdout=subprocess.PIPE,
            check=False,
        )
        code = result.stdout[-3:]
        if not result.returncode and code == b"200":
            return result.stdout[:-3]
        if code in (b"400", b"401", b"403", b"404"):
            raise SystemExit(f"Crossref rejected this request (HTTP {code.decode()}).")
        print("Network status", code, flush=True)
    raise SystemExit("Service unavailable. Try again later.")


def fetch(directory, max_pages):
    directory.mkdir(exist_ok=True, mode=0o700)
    cursor = "*"
    total = 0
    for index in range(1, max_pages + 1):
        path = directory / f"page{index:04d}.json.gz"
        if path.exists():
            with gzip.open(path) as stream:
                message = json.load(stream)["message"]
        else:
            data = request_page(cursor)
            message = json.loads(data)["message"]
            temporary = path.with_suffix(".tmp")
            with gzip.open(temporary, "wb", compresslevel=2) as stream:
                stream.write(data)
            temporary.replace(path)
        total += len(message["items"])
        print(f"{index} pages, {total} works in cache", flush=True)
        if len(message["items"]) < ROWS:
            break
        cursor = message["next-cursor"]


if __name__ == "__main__":
    fetch(Path(sys.argv[1]), int(sys.argv[2]))
