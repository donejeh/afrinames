import csv
import io
import json
import tempfile
import unittest
import unicodedata as ud
from pathlib import Path

from scripts import build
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
        given = set(self.files["AfriNames-NG-Given.txt"].decode().splitlines())
        family = set(self.files["AfriNames-NG-Family.txt"].decode().splitlines())
        self.assertEqual(given | family, set(self.names))
        self.assertEqual(len(given & family), self.stats["both"])
        self.assertIn("Ejeh", family)
        self.assertIn("Iremide", given)

    def test_distinct_spellings(self):
        self.assertEqual(self.names, sorted(self.names, key=str.casefold))
        self.assertEqual(len(self.names), len({ud.normalize("NFC", n).casefold() for n in self.names}))
        self.assertEqual(len(self.names), self.stats["included"])
        self.assertEqual(len(self.names), self.stats["given"] + self.stats["family"] - self.stats["both"])
        self.assertEqual(len(self.names), self.stats["individually_sourced"] + self.stats["wikidata_only"])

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

    def test_evidence_threshold_and_merging(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / "hold.csv").write_text("name,reason\nEze,Under review\n", encoding="utf-8")
            (data / "wikidata.csv").write_text(
                "name,kind,source,linked,languages,appearances\n"
                "Ada,given,https://www.wikidata.org/wiki/Q1,1,,2\n"
                "Eze,given,https://www.wikidata.org/wiki/Q4,2,,4\n"
                "Chi,given,https://www.wikidata.org/wiki/Q2,1,,1\n"
                "Ugo,given,https://www.wikidata.org/wiki/Q3,0,ibo,0\n", encoding="utf-8")
            p = data / "reviewed.csv"
            line = "Ada,family,https://example.org/reference\n"
            p.write_text("name,kind,source\n" + line, encoding="utf-8")
            names, roles, checked, stats = build.collect(data)
            self.assertEqual(names, ["Ada"])
            self.assertEqual(checked, {"Ada"})
            self.assertEqual(roles["Ada"], {"given", "family"})
            self.assertEqual(stats["held_out"], 3)
            p.write_text("name,kind,source\n" + line * 2, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate evidence"):
                build.collect(data)
            p.write_text("name,kind,source\nAda,given,\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "evidence"):
                build.collect(data)


if __name__ == "__main__":
    unittest.main()
