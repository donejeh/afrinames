import csv
import io
import json
import tempfile
import unittest
import unicodedata as ud
from pathlib import Path
from urllib.parse import urlsplit

from scripts import build, bylines
from scripts.wikidata.extract import count_tokens


class Dictionaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build.render()
        cls.names = json.loads(cls.files["AfriNames-NG.json"])
        cls.stats = json.loads(cls.files["stats.json"])

    def test_word(self):
        data = self.files["AfriNames-NG-Word.dic"]
        self.assertEqual(b"\xff\xfe", data[:2])
        self.assertEqual(data[2:].decode("utf-16-le"), "".join(n + "\r\n" for n in self.names))

    def test_libreoffice(self):
        data = self.files["AfriNames-NG-LibreOffice.dic"].decode("utf-8")
        self.assertEqual(data.splitlines()[:4], ["OOoUserDict1", "lang: <none>", "type: positive", "---"])
        self.assertEqual(data.splitlines()[4:], self.names)
        self.assertTrue(data.endswith("\n"))

    def test_text_and_csv(self):
        self.assertEqual(self.files["AfriNames-NG.txt"].decode().splitlines(), self.names)
        table = list(csv.DictReader(io.StringIO(self.files["AfriNames-NG.csv"].decode())))
        self.assertEqual([r["name"] for r in table], self.names)
        self.assertTrue(all(r["country"] == "NG" for r in table))
        self.assertEqual(sum(r["kind"] == "both" for r in table), self.stats["both"])

    def test_separate_lists(self):
        groups = []
        for kind in ("given", "family", "both"):
            lines = self.files[f"AfriNames-NG-{kind.title()}.txt"].decode().splitlines()
            self.assertEqual(len(lines), self.stats[kind])
            self.assertEqual(len(lines), len(set(lines)))
            groups.append(lines)
        all_groups = [name for lines in groups for name in lines]
        self.assertCountEqual(all_groups, self.names)
        self.assertIn("Ejeh", groups[1])
        self.assertIn("Iremide", groups[0])

    def test_distinct_spellings(self):
        self.assertEqual(self.names, sorted(self.names, key=str.casefold))
        self.assertEqual(len(self.names), len({build.collision_key(n) for n in self.names}))
        self.assertGreaterEqual(len(self.names), 20000)
        self.assertEqual(len(self.names), self.stats["included"])
        self.assertEqual(len(self.names), self.stats["verified"])
        self.assertEqual(len(self.names), sum(self.stats[k] for k in ("given", "family", "both")))
        self.assertEqual(len(self.names), sum(self.stats["methods"].values()))

    def test_evidence_export(self):
        table = list(csv.DictReader(io.StringIO(self.files["AfriNames-NG.csv"].decode())))
        with (build.DATA / "verified.csv").open(encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual([r["name"] for r in rows], self.names)
        for record, export in zip(rows, table):
            for field in ("source_a", "source_b", "doi_a"):
                self.assertEqual(record[field], export[field])
            self.assertNotEqual(urlsplit(record["source_a"]).hostname,
                                urlsplit(record["source_b"]).hostname)
            roles = {record["kind_a"], record["kind_b"]} - {"usage"}
            self.assertEqual(export["kind"], "both" if len(roles) == 2 else roles.pop())

    def test_registries_are_disjoint(self):
        keys = set()
        for stem in ("hold", "pending", "verified"):
            with (build.DATA / (stem + ".csv")).open(encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    key = build.collision_key(row["name"])
                    self.assertNotIn(key, keys)
                    keys.add(key)

    def test_motivation_and_diacritics(self):
        for name in ("Ejeh", "Enalegwu", "Temitope", "Busayo", "Onifade", "Iremide",
                     "Akinlowo", "Omokayode", "Kọ́lá", "Túbọ̀sún"):
            self.assertIn(name, self.names)
        self.assertNotIn("Ejehhx", self.names)

    def test_validation(self):
        for name in ("O’Neil", "Graham-Douglas", "Kọ́lá", "D'Marie"):
            build.check_name(name)
        for bad in ("", " Ejeh", "Ejeh\nExtra", "One Two", "N4me", "AA", "A--B", "=SUM", "A.",
                    ud.normalize("NFD", "Kọ́lá"), "A\u200bB"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build.check_name(bad)

    def test_one_person_one_count(self):
        def example(person, label):
            return {"person": {"value": person}, "label": {"value": label}}
        rows = [example("1", "Ada Ada"), example("1", "Ada Ada"), example("2", "Ada Eze")]
        self.assertEqual({"Ada": 2, "Eze": 1}, count_tokens({"results": {"bindings": rows}}))

    def test_conservative_collision_key(self):
        for forms in (("Kọ́lá", "KOLA", "kola", ud.normalize("NFD", "Kọ́lá")),
                      ("Mu’azu", "Mu'azu", "Muʼazu", "Muazu"),
                      ("Mary-Ann", "Maryann", "Mary Ann", "Ｍary‑Ann")):
            self.assertEqual(len({build.collision_key(s) for s in forms}), 1)
        self.assertNotEqual(build.collision_key("Enalegwu"), build.collision_key("Inalegwu"))

    def test_duplicate_across_roles_and_holds_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            hold = data / "hold.csv"
            hold.write_text("name,reason\n", encoding="utf-8")
            (data / "pending.csv").write_text("name,source,stage\n", encoding="utf-8")
            source = data / "verified.csv"
            example = (",".join(build.VERIFIED) + "\n"
                       "Kọ́lá,given,https://example.org/a,given,https://example.net/b,\n")
            source.write_text(example + "Kola,family,https://example.org/c,family,https://example.net/d,\n",
                              encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate spelling"):
                build.collect(data)
            source.write_text(example, encoding="utf-8")
            hold.write_text("name,reason\nKola,Needs review\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate spelling"):
                build.collect(data)

    def test_citations_to_public_records(self):
        paper = "https://doi.org/10.1000/first"
        public = "https://www.inecnigeria.org/documents/candidates.pdf"
        pair = dict(kind_a="given", kind_b="usage", source_a=paper,
                    source_b=public + "#page=3", doi_a="")
        self.assertEqual(build.validate_pair(pair), ("given", "publication-and-record"))
        for change in ({"kind_b": "family"}, {"source_b": public},
                       {"source_b": public + "#page=0"}, {"source_b": public + "#page=two"},
                       {"source_b": "https://www.nuc.edu.ng/directory.pdf"},
                       {"source_a": "https://www.wikidata.org/wiki/Q1", "source_b": paper}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build.validate_pair({**pair, **change})

    def test_shared_evidence_and_usage_only(self):
        link = "https://doi.org/10.1234/sample"
        mirrors = [url for url in build.INEC_PAGES if "inecnigeria.org" not in url]
        self.assertGreater(len(mirrors), 1)
        pair = dict(kind_a="given", kind_b="usage", source_a=link,
                    source_b=mirrors[0] + "#page=1", doi_a="")
        self.assertEqual(build.validate_pair(pair), ("given", "publication-and-record"))
        for change in ({"source_b": mirrors[0] + "#page=99999"},
                       {"source_a": mirrors[1] + "#page=2"},
                       {"source_b": "https://openalex.org/W1234", "kind_b": "family"},
                       {"source_b": "https://orcid.org/0000-0000-0000-0000", "kind_b": "given"},
                       {"source_a": "https://d-nb.info/gnd/123454",
                        "source_b": "https://www.idref.fr/123456789/id", "kind_b": "given"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build.validate_pair({**pair, **change})

    def test_aggregate_requires_a_nigerian_source_and_matching_role(self):
        table = build.TABLES["ons.xlsx"][0]
        pair = dict(kind_a="given", kind_b="given", source_a="https://doi.org/10.1234/ng",
                    source_b=table + "#Table_1!A70", doi_a="")
        self.assertEqual(build.validate_pair(pair), ("given", "name-statistics-and-record"))
        for change in ({"kind_a": "family"}, {"source_b": table},
                       {"kind_a": "family", "kind_b": "family"},
                       {"source_a": build.TABLES["first.xlsx"][0] + "#Sheet1!A120"},
                       {"source_a": "https://example.org/unknown"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build.validate_pair({**pair, **change})

    def test_pubmed_secondary_byline_needs_primary_doi(self):
        pair = dict(kind_a="family", kind_b="usage", source_a="https://pubmed.ncbi.nlm.nih.gov/123/",
                    source_b="https://openalex.org/W1234", doi_a="10.1234/ng")
        self.assertEqual(build.validate_pair(pair), ("family", "journal-byline-and-reference"))
        with self.assertRaises(ValueError):
            build.validate_pair({**pair, "doi_a": ""})

    def test_byline_audit_detects_the_same_doi_registrant(self):
        for url, primary in (("https://api.datacite.org/dois/10.1234/example", ""),
                             ("https://doi.org/10.1234/example", ""),
                             ("https://pubmed.ncbi.nlm.nih.gov/123/", "10.1234/example")):
            row = dict(name="Sample", source_a=url, doi_a=primary)
            with self.subTest(url=url):
                seen = bylines.primary_prefix(row)
                self.assertEqual(seen, bylines.prefix("https://doi.org/10.1234/another"))
                self.assertNotEqual(seen, bylines.prefix("10.4321/another"))
        with self.assertRaisesRegex(ValueError, "Missing primary DOI"):
            bylines.primary_prefix({**row, "doi_a": ""})

    def test_independence(self):
        pair = dict(kind_a="given", kind_b="given", source_a="https://pubmed.ncbi.nlm.nih.gov/1234/",
                    doi_a="10.1000/first", source_b="https://doi.org/10.2000/second")
        self.assertEqual(build.validate_pair(pair), ("given", "two-publications"))
        for change in ({"source_b": "https://doi.org/10.1000/first"},
                       {"source_b": "https://doi.org/10.1000/another"},
                       {"source_b": "https://doi.org/10.1000/first#page=2"},
                       {"source_b": "https://pubmed.ncbi.nlm.nih.gov/5678/"},
                       {"source_b": "http://example.org/page"}, {"source_b": ""},
                       {"source_a": "https://www.wikidata.org/wiki/Q12",
                        "source_b": "https://www.wikidata.org/wiki/Q13", "doi_a": ""},
                       {"source_a": "https://www.example.org/a",
                        "source_b": "https://example.org/b", "doi_a": ""},
                       {"doi_a": ""}, {"kind_b": "family"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build.validate_pair({**pair, **change})


if __name__ == "__main__":
    unittest.main()
