# Contribute to AfriNames

## Suggest a spelling

[Open the name form](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml). This first contribution channel requires a GitHub account. GitHub issues are public. Send one spelling, how it is used and how you know it. A public reference helps. Please leave out full identities, addresses, phone numbers, IDs and private documents.

You can also [report a dictionary test](docs/TESTING.md). It helps to know when a spelling is in the file but still gets underlined.

## Review a spelling

1. Check the [existing list](dictionaries/AfriNames-NG.txt) and [source records](data/ng). Preserve the letters, tone marks and punctuation as written. Enalegwu and Inalegwu are different spellings.
2. Find a reliable public example of that spelling in Nigerian usage. Check whether it is used as a given name, family name or both. A bearer’s account is useful even for an uncommon name. Keep uncertain roles or spellings open for a second opinion.
3. For an individually checked entry, add a row to `data/ng/reviewed.csv` in alphabetical order. Use a single name, `given` or `family`, and the public HTTPS reference. Add separate rows for two roles when supported. Record the evidence in the pull request. Avoid inferring an ethnicity, nationality or meaning from a name.
4. Run the build and tests in the [README](README.md#run-the-project). Commit both the source changes and the regenerated files. A maintainer reviews the evidence and checks the differences before merging. Opening an issue never changes the dictionary.

To correct a Wikidata entry, cite the item and the issue with it. If a correction cannot be made upstream immediately, add the spelling and a reason to `data/ng/hold.csv` and explain the change in your pull request. Resolve any corresponding individual record separately. The [source guide](docs/SOURCES.md) explains how to regenerate candidate data.

## Bulk sources and permissions

Open an issue about the source and licence before sharing a list. We need evidence that the data may be published, modified and redistributed. Never paste a commercial dataset, a private register or a generated list. An open-looking website alone does not establish reuse permission.

By contributing, you agree to the [MIT licence](LICENSE) for original code and documentation and [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) for the spelling data you are authorised to share. Keep upstream credits. Third-party works remain with their owners.
