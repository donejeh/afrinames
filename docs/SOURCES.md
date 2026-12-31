# How AfriNames checks a spelling

The Nigerian dictionary records **spellings in documented Nigerian use**. For each entry, the [register](../data/ng/verified.csv) identifies two separate public sources. Look up a spelling and follow both references to inspect the evidence yourself.

The checks establish that a spelling occurs in public records. They cannot tell us its meaning, origin, pronunciation or which spelling an individual prefers. A Nigerian institutional affiliation is evidence of use in Nigeria. It says nothing certain about the author's citizenship or ethnicity. Researchers, public figures and names in the Latin alphabet are overrepresented. Absence from the list says nothing about a name's validity.

## Evidence in the 24,027-spelling edition

| Evidence route in the [CSV](../dictionaries/AfriNames-NG.csv) | Spellings | What we checked |
| --- | ---: | --- |
| `publication-and-record` | 11,549 | A credited author at a Nigerian institution and a record from INEC, the NUC, Wikidata or ORCID. |
| `wikidata-and-reference` | 3,945 | A Wikidata name item and a separate record documenting the spelling. |
| `journal-byline-and-reference` | 3,862 | An unstructured byline in AJOL, DOAJ or OpenAlex and a separate record with an explicit role. |
| `two-publications` | 1,670 | A PubMed record and an independent Crossref journal article with the same spelling and role. |
| `name-statistics-and-record` | 1,429 | An aggregate name table and a separate reference documenting Nigerian use. |
| `library-and-reference` | 1,399 | A Nigerian bibliography entry or a Nigeria-linked library authority record paired with a separate source. |
| `directory-and-record` | 128 | A Nigerian university directory entry and a separate public usage record. |
| `individual-references` | 45 | Two public references including university pages, bylines, interviews and articles. |
| **Total** | **24,027** | **Each spelling counts once.** |

This edition keeps all 10,000 rows from the [previous register](https://github.com/donejeh/afrinames/blob/1cbb1f7fa0bfc2420a121ea248a0e1d9e58e7f5c/data/ng/verified.csv). The 14,027 additions include 466 spellings from the previous review list. **509 pending candidates and 4 holds** remain outside the downloads. We need 75,973 more verified spellings to reach 100,000.

### How many spellings had enough evidence?

The research lists for this edition contained 113,680 distinct spellings before we added the foreign name tables. We counted exact text in the extracted fields at this stage. A spelling can appear in several indexes for the same work. A Nigerian journal can also include authors based elsewhere.

After including the tables for corroboration, 54,860 spellings from those lists appeared in at least two collections. We grouped editions of the same directory together, counted library authority files as one collection and counted the international statistics as one collection. Removing earlier spellings and folding collisions left **44,637 possible additional entries** before checking independence, author roles, Nigerian use and unsuitable tokens. Of these, **14,027 passed**. These figures describe our research samples. They cannot estimate the total number of Nigerian names.

We use independent records as the standard for verification. Two mirrors, two pages in one directory or two databases indexing the same paper count once. Two independent publications can refer to the same person. For example, [Granta](https://granta.com/contributor/kola-tubosun/) and [World Literature Today](https://worldliteraturetoday.org/2024/july/rediscovering-soyinka-ebrohimie-road-kola-tubosun) both print Kọ́lá and Túbọ̀sún with their marks. Each spelling has its own row.

Most matches are automated. Publication and directory records can contain transcription errors. The two sources may also share an upstream source we could not identify. This edition has not undergone a full native-speaker review. Please [report a questionable entry](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml) with the evidence.

### Reading the register

- `name` is one attested spelling in Unicode NFC. We preserve punctuation, dots and tone marks. No variants are generated.
- `source_a` and `source_b` point to the evidence. The matching `kind_a` and `kind_b` describe how the spelling occurs there. A second reference marked `usage` supports the spelling only. For example, Enalegwu has one clear given-name reference and another spelling example.
- The export uses `given`, `family` or `both`. A role reflects these references and is not an exhaustive classification. Each spelling appears in exactly one of the three text files.
- `doi_a` identifies a PubMed article when its second reference is another publication. For Crossref and DataCite the primary DOI is already in the URL.

### Sources and safeguards

**Wikidata.** The [name item snapshot](https://github.com/donejeh/afrinames/blob/25e7236d277803a610a2efabef7ec18537076b92/data/ng/wikidata.csv) contains name items with an explicit given-name or surname class. The [queries](../scripts/wikidata) check links to Nigerian citizen records or an association with selected languages spoken in Nigeria. A native label must match the same item, role, language and underlying letters. Multiple Wikidata items count as one source.

**Public labels.** For 1,819 entries a second reference is an English label on a public Wikidata biography with a Wikimedia site link and a Nigerian citizenship statement. We matched a whole token and recorded it as `usage`. The label alone cannot establish a name's role.

**Short spellings and titles.** A short word can be a name, an abbreviation or a title. For new three-letter candidates outside the previous review list, we looked for occurrences in at least three collections with evidence connected to Nigeria. Only two references appear in the register. Where an honorific can also be a name, check whether it occurs alone in a structured field. For example, the earlier entry Hajiya has additional evidence as a whole given-name field in [Crossref](https://api.crossref.org/works/10.3390/medicines4040073) and [IdRef](https://www.idref.fr/108918173/id).

**Publication records.** We compared structured author fields in [Europe PMC](https://europepmc.org/RestfulWebService), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/) and [DataCite](https://support.datacite.org/docs/harvesting-datacite-doi-metadata). An author's own affiliation had to mention Nigeria and a recognised place or institution. We checked 11,434 PubMed citations from open-access records marked CC BY or CC0, 11,295 Crossref citations and 1,221 DataCite citations. DataCite's CC0 metadata includes journal articles, preprints, theses, reports, conference papers and books. We compare whole name tokens and exclude initials.

For the `two-publications` route we required different DOI prefixes, location labels and accompanying name components, plus the exact spelling in at least two distinct Nigerian citizen labels in the [Wikidata usage query](../scripts/wikidata/evidence.rq). For a given name we compared the surname field and vice versa. Only the publication citations appear in these rows.

**Additional journal bylines.** We checked 2,510 bylines in Nigerian journals indexed by African Journals Online, 166 from [DOAJ](https://doaj.org/terms/) and 1,277 from [OpenAlex](https://help.openalex.org/access/pricing/). DOAJ and OpenAlex article metadata are available under CC0. We required a Nigerian affiliation for the matching author in those two indexes. The OpenAlex sample used DOI-bearing articles without a PubMed ID. An AJOL journal's location alone cannot establish Nigerian use. These three sources provide spelling evidence only.

For a publication paired with an additional byline we compared accompanying name components and rejected matching DOI prefixes. We also compared titles across AJOL and Crossref or PubMed, including when an AJOL DOI was unavailable. We required distinct location labels for publication pairs involving OpenAlex. These checks help detect copies. Different DOI prefixes alone cannot establish independence.

AJOL source credit goes to Patricia Alonso-Álvarez (2025), [*AJOL dataset: structured metadata of articles and journals indexed in African Journals Online*, version 2](https://doi.org/10.5281/zenodo.15383374), Zenodo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered for Nigerian journals, normalised Unicode, checked individual spellings in credited author fields and linked the article records. Upstream metadata retains its original licence.

**ORCID.** The 2,041 citations point to public researcher records. We checked exact name tokens against the public country field `NG` in Charles Tapley Hoyt's [Easy ORCID snapshot](https://zenodo.org/records/13333068), 17 August 2024, CC0. Country association supports Nigerian use. We do not infer a role or citizenship from this field.

**National Universities Commission (NUC).** We checked 1,796 citations against the [2021 directory](https://www.nuc.edu.ng/nuc-directory-of-full-professors-2021/). A match requires a staff heading and a corresponding alphabetical index entry. Both appearances count as a single source.

**Independent National Electoral Commission (INEC).** We used 7,062 page references from the 2015, 2019, 2023 and 2027 candidate lists. These include the 2023 [state](https://www.inecnigeria.org/documents/resources/downloads/2023-GENERAL-ELECTION-FINAL-LIST-OF-CANDIDATES-FOR-STATE-ELECTIONS-GOVERNORSHIP-HOUSES-OF-ASSEMBLY.pdf) and [national](https://www.inecnigeria.org/documents/Final-List-of-Candidates-for-National-Elections-1.pdf) lists and the [other editions and mirrors](../scripts/inec_editions.csv). Only whole words in the candidate name column qualify. The lists count together as one source. They document the spelling only. No role is inferred from name order.

The PDF citations point to physical page numbers. For comparisons between bylines and public records we checked accompanying name components to reduce repeated bylines. AfriNames publishes individual spellings and source links. It does not include rosters or political affiliations. Other references include university pages, journalism and published bylines. Some earlier references were checked through indexed excerpts.

### Library authority records

Library authority records document the forms of names that cataloguers use to identify authors and other creators. We check the entire given name or surname field in a record linked to Nigeria. A country link alone cannot identify a name's language or cultural origin. The three catalogues can share material, so we never use two of them to verify one spelling.

* German National Library, [Integrated Authority File (GND)](https://sparql.dnb.de/), CC0. The record must have [geographic area code](https://d-nb.info/standards/vocab/gnd/geographic-area-code.html) `XC-NG` as its only area code.
* Agence bibliographique de l’enseignement supérieur (Abes), [IdRef](https://abes.fr/reseaux-idref-orcid/reutiliser-les-donnees-idref/formats-de-donnees-disponibles/), Licence Ouverte, retrieved 31 December 2026. The citizenship field must include Nigeria.
* Bibliothèque nationale de France, [data.bnf.fr](https://data.bnf.fr/en/licence), Licence Ouverte, retrieved 31 December 2026. The associated country field must include Nigeria ([MARC country code](https://www.loc.gov/marc/countries/countries_regional.html) `nr`).

Run `python3 scripts/verify_libraries.py data/ng/verified.csv` to repeat these checks against the live catalogues. This command requires internet access. The BnF check requests the cited public catalogue IDs in batches. The other checks query the catalogues by country. All spelling comparisons happen locally.

### Nigerian book authors

The National Library of Nigeria's *National Bibliography of Nigeria* documents books published in Nigeria or connected to Nigeria. We require separate Nigerian evidence because the bibliography can include reprints. We cite the page where an author heading and the book's byline agree on the spelling in one ISBN entry. Both occurrences together count as a single source. A second independent reference is still required. Citations point into the original PDFs. Those publications remain outside this project's CC0 dedication.

For an optional check, save the [2002 edition](https://nigeriareposit.nln.gov.ng/server/api/core/bitstreams/8e78faa5-5497-4113-84eb-c1a72ab096ad/content), [2013 supplementary edition](https://nigeriareposit.nln.gov.ng/server/api/core/bitstreams/5897272e-fa65-4d20-98a9-244985ba9267/content) and [2015 edition](https://nigeriareposit.nln.gov.ng/server/api/core/bitstreams/47011a09-d2c6-4aae-add2-a4a53c8cb6bb/content) as `2002.pdf`, `2013.pdf` and `2015.pdf` in one folder. With Poppler's `pdftotext` available, run `python3 scripts/verify_nbn.py data/ng/verified.csv /path/to/folder`. Poppler may report PDF syntax warnings for the 2002 edition. We cross-checked those spelling matches using PDFium.

### Aggregate name statistics

For each citation below, a separate reference must document Nigerian usage. An aggregate table confirms that the same spelling occurs as a given name or surname elsewhere. It cannot establish nationality, language or cultural origin. AfriNames records the spelling, role and citation. The source tables and their population statistics are outside the project's CC0 dedication.

* Office for National Statistics, licensed under the [Open Government Licence v.3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). [Baby names in England and Wales, 1996 to 2025](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/babynamesinenglandandwalesfrom1996).
* US Census Bureau, [2020 first and last names](https://www.census.gov/topics/population/genealogy/data/2020_names.html) and [2010 surnames](https://www.census.gov/topics/population/genealogy/data/2010_surnames.html). [Social Security Administration baby names](https://www.ssa.gov/oact/babynames/limits.html), 1880–2025, via [nkrishnaswami's CC0 snapshot](https://huggingface.co/datasets/nkrishnaswami/us-ssa-baby-names-national/tree/b10af862de8b3bb8d315b2e11d1a334813b3ed8d). We exclude SSA entries of 15 characters or more due to possible truncation.
* Adapted from Statistics Canada, [First names at birth by sex at birth, selected indicators, Table 17-10-0147-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1710014701), 1991–2025. This does not constitute an endorsement by Statistics Canada of this product. [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence).
* Insee, [Fichier des prénoms, 1900–2024](https://www.insee.fr/fr/statistiques/8894961), 9 July 2025. Christian Quest, [Liste de prénoms et patronymes](https://www.data.gouv.fr/datasets/liste-de-prenoms-et-patronymes), 14 October 2018, aggregate spellings derived from Insee's SIRENE data. [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence). We require at least five occurrences in the cited row for the Canadian and SIRENE tables.

The fragment after `#` identifies a worksheet and cell or CSV record counting the header as record 1. Some browsers ignore this fragment when downloading the file. Download the cited files into a local folder using the URLs and local filenames in `TABLES` in `verify_names.py`. Run `python3 scripts/verify_names.py data/ng/verified.csv /path/to/folder`. The check compares each file's SHA-256 digest, cited location, role and spelling after Unicode NFC normalization and case folding. A revised source file will fail the digest check until reviewed.

## How we prevent duplicates

The build rejects repeats across the verified, pending and hold registers, even across different roles. It compares lowercased Unicode text after compatibility decomposition, case folding and removal of marks and separators. This makes Kola and Kọ́lá collide, as do Muazu and Mu'azu. The comparison key never becomes a dictionary entry. Enalegwu and Inalegwu have different letters and are checked separately.

A collision can flag **two valid forms**. We select one documented form for this milestone and leave decisions on other forms open to community review. The website points out related spellings without claiming an exact match. A word processor may still flag an omitted variant.

The [pending list](../data/ng/pending.csv) marks spellings from the [original preview](https://github.com/donejeh/afrinames/tree/25e7236d277803a610a2efabef7ec18537076b92/dictionaries) as `preview` and other unresolved name items as `candidate`. [Holds](../data/ng/hold.csv) document specific concerns. Neither list contributes to the total.

## Recheck evidence

The [normal build](../README.md#run-the-project) works offline. It checks the register, link formats, source separation, paired DOI prefixes, roles and duplicate keys. A maintainer still needs to inspect the sources for new submissions and rule out copies. Automated tests do not visit websites.

The optional commands below access public services or use local reference files. Run from the repository root with Python 3.9 or newer. Keep the temporary folder private. Our checks date from 31 December 2026. Some underlying snapshots are older. Services can revise or remove records.

```sh
work=$(mktemp -d)
python3 scripts/wikidata/fetch.py "$work/snapshot"
python3 scripts/wikidata/extract.py "$work/snapshot" "$work/wikidata.csv"
python3 scripts/wikidata/verify.py data/ng/verified.csv "$work/wikidata.csv" "$work/snapshot/counts.json"
python3 scripts/fetch_crossref.py "$work/crossref" 100
python3 scripts/verify_publications.py "$work/crossref"
```

The Crossref fetch uses curl and requests journal article author metadata and DOIs for a Nigeria affiliation query. The original query returned 98 pages. Increase the page limit if the final page is full. For a single example, add `--name Aanuoluwapo` to the final command. The audit rechecks exact tokens, roles and Nigerian affiliations, along with the primary PubMed DOI for byline pairs and differing author components for PubMed and Crossref pairs. Resolve any missing items against the source links. Review location labels separately.

To check the PDF citations, download the NUC directory and the two 2023 INEC publications linked above. Run the following with Poppler's `pdftotext` installed. Both scripts verify file hashes before checking the cited pages. The INEC check also validates the table columns. Its optional `--fetch` flag downloads missing cited supplements from the [edition list](../scripts/inec_editions.csv) into the temporary folder.

```sh
python3 scripts/verify_nuc.py directory.pdf data/ng/verified.csv --check
python3 scripts/verify_civic.py data/ng/verified.csv state.pdf federal.pdf --extra-dir "$work/inec" --fetch
```

For AJOL, extract `ajol_journals.csv`, `ajol_pub.csv` and `ajol_pub_author.csv` from [version 2](https://zenodo.org/records/15383374) into `$work/ajol`. For ORCID, save the unchanged [records.jsonl.gz](https://zenodo.org/records/13333068/files/records.jsonl.gz?download=1) file in `$work` (921 MB). These two checks use local files. The remaining commands query the public metadata services by citation identifier.

```sh
python3 scripts/verify_ajol.py data/ng/verified.csv "$work/ajol"
python3 scripts/verify_orcid.py data/ng/verified.csv "$work/records.jsonl.gz"
python3 scripts/verify_datacite.py data/ng/verified.csv
python3 scripts/verify_doaj.py data/ng/verified.csv
python3 scripts/verify_openalex.py data/ng/verified.csv
```

The scripts confirm the cited fields. A source can be revised after our checks. For new publication pairs inspect the article titles, DOI prefixes, author context and affiliations. The register omits full bylines and comparison keys.

## Reuse

We dedicate our rights in the AfriNames spelling register and downloads to the public under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Wikidata contributors publish their structured data under the same dedication. Upstream material retains its original terms. Keep the source credits and licence notices above with any reusable source material. AfriNames does not reproduce those pages or grant rights to their text, images or collections. No commercial name database, generated test names or scraped contact lists are included.

The [MIT licence](../LICENSE) covers the original code and documentation. The README image is a cropped adaptation of Iremide's post as shared by Instablog9ja. The original post and third-party branding remain with their respective owners and are excluded from the code and data licences.
