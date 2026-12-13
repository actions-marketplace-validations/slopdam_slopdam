# Third-Party Notices

External components that slopdam includes or uses, and their licenses. The policy for adding new ones is in [CONTRIBUTING.md](CONTRIBUTING.md#dependencies-and-data).

## Current state (1.2.0)

- **Runtime dependencies: none.** slopdam uses only the Python standard library.
- **Bundled third-party code: none.**
- **Data:** the emoji ranges in every package (`_EMOJI_BASE` in `src/slopdam/rules.py`, `charsets.emoji` in `spec/rules.json` and the ports' copies of it) are generated from Unicode's `emoji-data.txt`, kept unchanged in the repository at `scripts/data/emoji-data.txt`. See [Unicode data](#unicode-data).

## Optional extra `slopdam[chatter]` (not installed by default)

| Component | Used for | License (SPDX) |
|---|---|---|
| [transformers](https://pypi.org/project/transformers/) | Loading and running the chatter model | `Apache-2.0` |
| [PyTorch](https://pypi.org/project/torch/) | Running the chatter model | `BSD-3-Clause` |
| [slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger) | Model weights, downloaded from the Hugging Face Hub on first use, fine-tuned from [distilbert-base-multilingual-cased](https://huggingface.co/distilbert/distilbert-base-multilingual-cased) | `Apache-2.0` |

## Development dependencies (not shipped)

| Component | Used for | License (SPDX) |
|---|---|---|
| [pytest](https://pypi.org/project/pytest/) | Tests | `MIT` |
| [hatchling](https://pypi.org/project/hatchling/) | Build backend | `MIT` |

## Planned data

When any of the following is bundled, its full license text will be added here and the data file will record its source and version.

| Data | Purpose | License (SPDX) | Source |
|---|---|---|---|
| Unicode `confusables.txt` (UTS #39) | Reference for dash look-alikes | `Unicode-3.0` | https://www.unicode.org/Public/security/latest/ |
| Unicode license text | | | https://www.unicode.org/license.txt |

## Unicode data

| Data | Version | Used for | License (SPDX) | Source |
|---|---|---|---|---|
| `emoji-data.txt` (UTS #51) | 17.0 | Generating the emoji ranges (`scripts/emoji_ranges.py`) | `Unicode-3.0` | https://www.unicode.org/Public/17.0.0/ucd/emoji/emoji-data.txt |

Unicode and the Unicode Logo are registered trademarks of Unicode, Inc. slopdam is not affiliated with or endorsed by Unicode, Inc.

```text
UNICODE LICENSE V3

COPYRIGHT AND PERMISSION NOTICE

Copyright © 1991-2026 Unicode, Inc.

NOTICE TO USER: Carefully read the following legal agreement. BY
DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.

Permission is hereby granted, free of charge, to any person obtaining a
copy of data files and any associated documentation (the "Data Files") or
software and any associated documentation (the "Software") to deal in the
Data Files or Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, and/or sell
copies of the Data Files or Software, and to permit persons to whom the
Data Files or Software are furnished to do so, provided that either (a)
this copyright and permission notice appear with all copies of the Data
Files or Software, or (b) this copyright and permission notice appear in
associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS.

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
FILES OR SOFTWARE.

Except as contained in this notice, the name of a copyright holder shall
not be used in advertising or otherwise to promote the sale, use or other
dealings in these Data Files or Software without prior written
authorization of the copyright holder.
```
