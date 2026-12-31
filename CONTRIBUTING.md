# Contribute to AfriNames

## Suggest a spelling

[Open the name form](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml). This first contribution channel requires a GitHub account. GitHub issues are public. Send one spelling, how it is used and how you know it. A public reference helps. Please leave out full identities, addresses, phone numbers, IDs and private documents.

You can also [report a dictionary test](docs/TESTING.md). It helps to know when a spelling is in the file but still gets underlined.

## Review a spelling

1. Look for the spelling in the [register](data/ng/verified.csv), [pending list](data/ng/pending.csv) and [holds](data/ng/hold.csv). Check variants with and without marks, apostrophes or hyphens. Keep distinct letter sequences such as Enalegwu and Inalegwu separate.
2. Find two independent public references that show the exact spelling. At least one must document Nigerian use. A second copy of the same article or two pages in one directory count as one source. Describe how you checked independence in the pull request. If you have just one example, open an issue so others can help.
3. Enter one row in `data/ng/verified.csv` in alphabetical order. Record each source's use as `given` or `family`. Use `usage` in the second role only if that source clearly supports the spelling but leaves its role unclear. If you have evidence for both roles, include both on the same row. See the [evidence rules](docs/SOURCES.md) for paired publications.
4. Remove the matching pending row when promoting a spelling. Resolve any hold explicitly. To withdraw a disputed entry, move it to `data/ng/hold.csv` with a short reason. If two forms collide, discuss the evidence and propose which spelling to display. Never strip a tone mark or add punctuation to get past a check.
5. Run the [offline build and tests](README.md#run-the-project). Commit both the source changes and the regenerated files. A maintainer checks the evidence and the dictionary changes before merging. Submitting an issue alone never changes the downloads.

### Choosing independent sources

A public name statistic can corroborate the spelling and role if another source documents Nigerian use. Cite the table and cell or row. Keep a separate record of the publisher and licence. Treat multiple library catalogues, editions of one directory and mirrors of a candidate list as one source each. For journal evidence, compare the titles, DOIs and bylines. A second index can point to the same paper.

If a word could be an honorific, initial or abbreviation, look for an entire given-name or surname field that contains just that spelling. Flag uncertain cases for review. A name's absence from the dictionary says nothing about whether someone spells their name correctly.

## Bulk sources and permissions

Open an issue about the source and licence before sharing a list. We need evidence that the data may be published, modified and redistributed. Never paste a commercial dataset, a private register or a generated list. An open-looking website alone does not establish reuse permission.

By contributing, you agree to the [MIT licence](LICENSE) for original code and documentation and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for the spelling data you are authorised to share. Keep upstream credits. Third-party works remain with their owners.
