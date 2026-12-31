# How a spelling gets into AfriNames

This edition records **names used by Nigerians**. A name can occur in many countries. The data is unsuitable for inferring a person's ethnicity, religion, citizenship or language. Public figures are overrepresented. A missing spelling tells us about our coverage, never about the validity of someone's name.

## Evidence

The Nigerian preview combines two routes. The [CSV export](../dictionaries/AfriNames-NG.csv) marks the evidence route for each spelling.

- **Individual**. [reviewed.csv](../data/ng/reviewed.csv) cites a public example for the spelling. These include Nigerian university pages, bylines and interviews. Review covers the spelling in context. It does not certify pronunciation, linguistic origin or all possible uses. Some sources were checked in indexed excerpts. A rare spelling can qualify by this route even if it never occurs in the Wikidata snapshot.
- **Wikidata**. [wikidata.csv](../data/ng/wikidata.csv) includes candidates from [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Licensing), retrieved on 31 December 2026. The preview requires an explicit name item, at least three characters and an exact token match in at least two distinct Nigerian citizen records. [Manual holds](../data/ng/hold.csv) override this rule. These are automated attestations within one source. They still need independent review.

A spelling with both routes gets the individual label. Check the source tables for role-specific evidence. A spelling may be both a given name and a surname. We count it once in the combined dictionary. A different spelling with tone marks counts separately only with its own evidence.

## What the Wikidata columns mean

| Field | Meaning |
| --- | --- |
| name | One attested spelling, normalised to Unicode NFC. |
| kind | Given or family name, based on an explicit name class. |
| source | A link to a name item. We omit individual profiles. |
| linked | Count of distinct Nigerian citizens explicitly linked to the item in this role whose English label also contains the spelling. |
| languages | Language codes recorded on the name item in the selected queries. A blank value means no such match. |
| appearances | Number of distinct Nigerian citizen records whose English label contains the exact spelling as a whitespace-separated token, regardless of role. |

The queries keep items with an explicit given-name or family-name class. [Primary links](../scripts/wikidata/primary.rq) use P735 and P734. [Language associations](../scripts/wikidata/indigenous.rq) use P407 on name items for a selection of languages spoken in Nigeria. These are alternative routes to candidate status. A zero in `linked` means the language route supplied the candidate.

[Native labels](../scripts/wikidata/native.rq) qualify as candidates only when the name item, role, language and base letters match a language record. We use the exact recorded spelling. We never add or remove tone marks to invent variants. [Appearance counts](../scripts/wikidata/evidence.rq) come from distinct human items with Nigerian citizenship (P27 and Q1033). A matching token can be a title or an ambiguous word. Counts are neither population estimates nor independent checks. Do not sum them across rows.

## Reproduce or refresh

The normal build is offline. The following optional commands query Wikidata and write a separate candidate snapshot in a new directory. Run from the repository root with Python 3.9 or newer.

```sh
python3 scripts/wikidata/fetch.py build/snapshot
python3 scripts/wikidata/extract.py build/snapshot build/proposed.csv
git diff --no-index data/ng/wikidata.csv build/proposed.csv
```

The diff command exits with status 1 if there are differences. The public endpoint can time out, and the live data changes. Use a fresh output path for retries. Keep temporary files private. Review changes before replacing the checked-in CSV, especially ambiguous terms and names with few matches. Run the offline tests and review the generated dictionary diff before merging.

## Reuse

The AfriNames spelling data and exports are available under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Wikidata contributors publish their structured data under the same dedication. The other linked pages document individual spellings. AfriNames does not reproduce those pages or grant rights to their text, images or collections. No commercial name database, generated test names or scraped contact lists are included.

The [MIT licence](../LICENSE) covers the original code and documentation. The README image is a cropped adaptation of Iremide's post as shared by Instablog9ja. The original post and third-party branding remain with their respective owners and are excluded from the code and data licences.
