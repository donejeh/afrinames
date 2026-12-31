# How AfriNames checks a spelling

The Nigerian dictionary records **spellings in documented Nigerian use**. For each entry, the [register](../data/ng/verified.csv) identifies two separate public sources. Look up a spelling and follow both references to inspect the evidence yourself.

The checks establish that a spelling occurs in public records. They cannot tell us its meaning, origin, pronunciation or which spelling an individual prefers. A Nigerian institutional affiliation is evidence of use in Nigeria. It says nothing certain about the author's citizenship or ethnicity. Researchers, public figures and names in the Latin alphabet are overrepresented. Absence from the list says nothing about a name's validity.

## Evidence in the 5,000-spelling edition

| Evidence route in the [CSV](../dictionaries/AfriNames-NG.csv) | Spellings | What we checked |
| --- | ---: | --- |
| `wikidata-and-reference` | 3,650 | A Wikidata name item and a separate publication, directory or public reference with the same spelling. |
| `two-publications` | 1,305 | A PubMed record and a separate journal article in Crossref with the same spelling and role. |
| `individual-references` | 45 | Two public references including university pages, bylines, interviews and articles. |
| **Total** | **5,000** | **One entry per spelling across all three routes.** |

We use independent records as the standard for verification. Two mirrors, two pages in one directory or two databases indexing the same paper count once. Two independent publications can refer to the same person. For example, [Granta](https://granta.com/contributor/kola-tubosun/) and [World Literature Today](https://worldliteraturetoday.org/2024/july/rediscovering-soyinka-ebrohimie-road-kola-tubosun) both print Kọ́lá and Túbọ̀sún with their marks. Each spelling has its own row.

Most matches are automated. Publication and directory records can contain transcription errors. The two sources may also share an upstream source we could not identify. This edition has not undergone a full native-speaker review. Please [report a questionable entry](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml) with the evidence.

### Reading the register

- `name` is one attested spelling in Unicode NFC. We preserve punctuation, dots and tone marks. No variants are generated.
- `source_a` and `source_b` point to the evidence. The matching `kind_a` and `kind_b` describe how the spelling occurs there. A second reference marked `usage` supports the spelling only. For example, Enalegwu has one clear given-name reference and another spelling example.
- The export uses `given`, `family` or `both`. A role reflects these references and is not an exhaustive classification. Each spelling appears in exactly one of the three text files.
- `doi_a` is required when comparing PubMed with a DOI link. It identifies the first article so that the two works can be compared even when their URLs look unrelated.

### Sources and safeguards

**Wikidata.** The [snapshot used for this edition](https://github.com/donejeh/afrinames/blob/25e7236d277803a610a2efabef7ec18537076b92/data/ng/wikidata.csv) contains name items with an explicit given-name or surname class. The [queries](../scripts/wikidata) check links to Nigerian citizen records or an association with selected languages spoken in Nigeria. A native label must match the same item, role, language and underlying letters. Multiple Wikidata items count as one source.

**Journal publications.** We compared structured author fields in [Europe PMC](https://europepmc.org/RestfulWebService) and [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/). The credited author's own affiliation had to mention Nigeria and a recognised place or institution. Europe PMC results were limited to open-access records marked CC BY or CC0. We compare whole name tokens, excluding initials. Use the PubMed link to view the citation or look up a DOI in Crossref to inspect deposited metadata.

For every paired publication we required different DOI prefixes, different location labels and a different accompanying name component. For a given name we compared the surname field, and vice versa. These safeguards reduce the risk of counting the same byline twice. Different prefixes alone do not prove different publishers. We also required the exact spelling in at least two distinct Nigerian citizen labels in the [Wikidata usage query](../scripts/wikidata/evidence.rq). Only the two publication citations appear on these rows. We do not publish full bylines or author comparison keys.

**Directories and individual sources.** We cross-checked 29 spellings against the [National Universities Commission directory](https://www.nuc.edu.ng/nuc-directory-of-full-professors-2021/). Both the staff heading and the alphabetical index must match. A PDF link uses the physical page number. Other individual references include public institutional pages, journalism and published bylines. Some earlier sources were checked through indexed excerpts. The project keeps the spelling and a citation, never a copy of a staff directory.

## How we prevent duplicates

The build rejects repeats across the verified, pending and hold registers, even across different roles. It compares lowercased Unicode text after compatibility decomposition, case folding and removal of marks and separators. This makes Kola and Kọ́lá collide, as do Muazu and Mu'azu. The comparison key never becomes a dictionary entry. Enalegwu and Inalegwu have different letters and are checked separately.

A collision can flag **two valid forms**. We select one documented form for this milestone and leave decisions on other forms open to community review. The website points out related spellings without claiming an exact match. A word processor may still flag an omitted variant.

The [previous preview](https://github.com/donejeh/afrinames/tree/25e7236d277803a610a2efabef7ec18537076b92/dictionaries) had 2,962 spellings. We retained 2,800 exactly and added 2,200. Of the remaining entries, 157 moved to [pending review](../data/ng/pending.csv) and five share a comparison key with a selected form. The [pending list](../data/ng/pending.csv) marks earlier downloads as `preview` and other unresolved candidates from that snapshot as `candidate`. [Holds](../data/ng/hold.csv) document specific concerns. Neither list contributes to the total.

## Recheck evidence

The [normal build](../README.md#run-the-project) works offline. It checks the register, link formats, source separation, paired DOI prefixes, roles and duplicate keys. A maintainer still needs to inspect the sources for new submissions and rule out copies. Automated tests do not visit websites.

The optional commands below access public services or use local reference files. Run from the repository root with Python 3.9 or newer. Keep the temporary folder private. The snapshot dates from 31 December 2026. Services can revise or remove records.

```sh
work=$(mktemp -d)
python3 scripts/wikidata/fetch.py "$work/snapshot"
python3 scripts/wikidata/extract.py "$work/snapshot" "$work/wikidata.csv"
python3 scripts/fetch_crossref.py "$work/crossref" 100
python3 scripts/verify_publications.py "$work/crossref"
```

The Crossref fetch uses curl and requests journal article author metadata and DOIs for a Nigeria affiliation query. The original query returned 98 pages. Increase the page limit if the final page is full. For a single example, add `--name Aanuoluwapo` to the final command. The audit rechecks exact tokens, roles and Nigerian affiliations, along with the PubMed DOI and differing author components for paired works. Resolve any missing items against the source links. Review location labels separately.

To recheck the NUC matches, save the linked 2021 directory locally and run the following with Poppler's `pdftotext` installed. The script checks the edition's hash and matches candidate spellings to both the heading and index.

```sh
python3 scripts/verify_nuc.py directory.pdf data/ng/verified.csv > "$work/nuc.csv"
```

## Reuse

The AfriNames spelling data and exports are available under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Wikidata contributors publish their structured data under the same dedication. The other linked pages document individual spellings. AfriNames does not reproduce those pages or grant rights to their text, images or collections. No commercial name database, generated test names or scraped contact lists are included.

The [MIT licence](../LICENSE) covers the original code and documentation. The README image is a cropped adaptation of Iremide's post as shared by Instablog9ja. The original post and third-party branding remain with their respective owners and are excluded from the code and data licences.
