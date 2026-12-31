# AfriNames 🇳🇬

**A free spelling dictionary for African names, starting with Nigeria.** Add one file to your desktop word processor so you can write names like Iremide, Ejeh and Enalegwu without teaching it each spelling yourself.

[Search your name](https://donejeh.github.io/afrinames/) · [Download for Word](https://github.com/donejeh/afrinames/raw/refs/heads/main/dictionaries/AfriNames-NG-Word.dic) · [Download for LibreOffice](https://github.com/donejeh/afrinames/raw/refs/heads/main/dictionaries/AfriNames-NG-LibreOffice.dic) · [Installation](#installation) · [Suggest a name](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml)

## Why we started

<img src="docs/images/why-afrinames.png" width="520" alt="Dear Microsoft Word our Nigerian names are not grammatical errors">

*Iremide, in a post shared by Instablog9ja. Image adapted from the original screenshot.*

One person in the comments explained how to add a name to Word. Another said Nigerians should build our own dictionary. AfriNames brings those ideas together. When someone contributes a spelling, everyone can benefit from the next download.

## Nigerian preview

**24,027 unique spellings, each backed by two public references.** We need 75,973 more verified spellings to reach 100,000. [Check your name](https://donejeh.github.io/afrinames/) and select **View sources** to see the two records for your spelling.

| Where a spelling appears in the evidence | Spellings |
| --- | ---: |
| [Given names only](dictionaries/AfriNames-NG-Given.txt) | 9,640 |
| [Surnames only](dictionaries/AfriNames-NG-Family.txt) | 13,693 |
| [Both uses](dictionaries/AfriNames-NG-Both.txt) | 694 |
| [Combined dictionary](dictionaries/AfriNames-NG.txt) | **24,027** |

Each spelling appears in just one of the three lists. For example, Adebayo appears under **Both** and counts once. The build also catches differences in case, Unicode, punctuation and accent marks that could inflate the total.

We check **documented spelling in Nigerian use**. Most checks compare public records automatically. Native speakers have yet to review the full list. [How we check spellings](docs/SOURCES.md) explains the evidence, the limits of these checks and what changed since the first preview.

[JSON](dictionaries/AfriNames-NG.json) · [CSV with evidence links](dictionaries/AfriNames-NG.csv) · [Current counts](dictionaries/stats.json) · [Awaiting review](data/ng/pending.csv)

## Installation

**Preview status** — The files have passed automated format and content checks. We still need [desktop test reports](docs/TESTING.md) for Word on Windows and Mac and for LibreOffice Writer. Custom dictionaries address spelling. Grammar suggestions and AutoCorrect are separate features.

### Microsoft Word on Windows or Mac

1. [Download AfriNames-NG-Word.dic](https://github.com/donejeh/afrinames/raw/refs/heads/main/dictionaries/AfriNames-NG-Word.dic). Save it somewhere permanent, such as a folder in Documents. Keep the `.dic` extension.
2. On **Windows**, open **File → Options → Proofing → Custom Dictionaries → Add**. On **Mac**, open **Word → Preferences → Spelling & Grammar → Dictionaries → Add**.
3. Select the file, tick its checkbox and confirm. Leave your personal dictionary as the default. If Word ignores custom dictionaries, clear **Suggest from main dictionary only** in the spelling preferences.
4. Open a fresh document. Try a line from the [test guide](docs/TESTING.md). To disable AfriNames, untick its entry.

See [Microsoft's instructions for adding a custom dictionary](https://support.microsoft.com/en-us/word/add-or-edit-words-in-a-spell-check-dictionary). This file targets the desktop app.

### LibreOffice Writer

1. [Download AfriNames-NG-LibreOffice.dic](https://github.com/donejeh/afrinames/raw/refs/heads/main/dictionaries/AfriNames-NG-LibreOffice.dic). It uses a different format from the Word download.
2. Open **Tools → Options** or **LibreOffice → Preferences** on Mac. Under **LibreOffice → Paths**, find the [Dictionaries folder](https://help.libreoffice.org/latest/en-US/text/shared/optionen/01010300.html), usually named `wordbook`.
3. Close LibreOffice, copy the file into that folder and reopen Writer. Under **Languages and Locales → [Writing Aids](https://help.libreoffice.org/latest/en-US/text/shared/01/06010101.html)**, enable the AfriNames user dictionary. Older versions may label this section **Language Settings**.

**Updates** — Close the app and replace only the AfriNames file with the new version. The dictionaries work locally and do not update themselves.

## Run the project

You only need Python 3.9 or newer. The dictionary build uses the standard library and the files in this repository. No API key, database or paid service is required.

```sh
git clone https://github.com/donejeh/afrinames.git
cd afrinames
python3 scripts/build.py
python3 -m unittest discover -s tests -v
python3 scripts/build.py --check
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the local name search](http://127.0.0.1:8000/) in a browser. Press **Ctrl+C** to stop the server. On Windows, use `py -3` in place of `python3`. The website reads the [JSON list](dictionaries/AfriNames-NG.json) on load. **View sources** fetches the [evidence register](data/ng/verified.csv) once. Lookups stay in the browser. The server is only needed to preview the website.

## Contribute

[Suggest a spelling](https://github.com/donejeh/afrinames/issues/new?template=suggest-name.yml), [report a test](docs/TESTING.md) or [open a pull request](CONTRIBUTING.md). GitHub suggestions are public. Please share one spelling at a time and leave out contact details.

[Code and original documentation — MIT](LICENSE) · [Spelling data — CC0 1.0](docs/SOURCES.md#reuse)
