# Governance

[English](GOVERNANCE.md) | [한국어](GOVERNANCE.ko.md)

## Roles

| Role | Can | How to become one |
|---|---|---|
| Contributor | Open issues and pull requests, review | Anyone |
| Committer | Approve and merge pull requests, triage issues | Nominated by a maintainer after five or more substantial merged pull requests |
| Maintainer | Release, set the roadmap, handle security reports, grant roles | Chosen from committers by agreement of the maintainers |

The founder is the only maintainer for now. The decision rules below apply in full once there are three maintainers.

## Decisions

- Regular pull requests: one committer approval.
- **Output changes** (`[output-change]`): two approvals, at least one from a maintainer.
- Changes to the license, this document, or the profile and level system: agreement of all maintainers, after a public discussion of at least 7 days.
- If maintainers cannot agree, a majority vote decides; on a tie, the founder decides.

## Versioning and output stability

slopdam changes the format of people's logs, so a change in output is a compatibility change. We follow [Semantic Versioning](https://semver.org/) and treat **the output for existing input** as part of the public API.

| Change | While 0.x | From 1.0 |
|---|---|---|
| Bug fix, including clear false positives | Patch | Patch |
| New rule, off by default or `strict` only | Patch | Minor |
| New rule, on by default in `basic` | Minor | **Major**, or ship it off by default until the next major |
| Different output from an existing rule | Minor | Major |
| Unicode data update | Minor | Minor, listing newly matched characters in the changelog |
| Different default profile or level | Minor | Major |

### What 1.0 freezes

From slopdam 1.0.0, spec version 1 is frozen: the meaning of the files in [spec/](spec/README.md), the profiles, levels and defaults, and the expected output of every conformance case in a release stay the same for the whole 1.x series. Every package in this repository runs those cases in CI, so the promise holds in every language, whatever each package's own version number is.

- `scripts/check_frozen.py` runs in CI and compares `spec/` with the last release tag. A pull request that changes an expected output, removes a case or changes a default fails, unless it starts a new major version.
- A fix that must change an existing output in a minor or patch release (a clear false positive) lists the case in `spec/output-changes.json` with the version and the reason, and the changelog names it under "Output changes".
- New cases can be added at any time; they pin behavior that was not pinned before.

To keep the output you have, pin the major version: `slopdam>=1,<2` (pip), `^1.0.0` (npm), and the same for the other packages once they reach 1.0. There is no separate rule set setting.

## Releases

- Pushing a tag `vX.Y.Z` publishes to PyPI through GitHub Actions with Trusted Publishing.
- Release notes come from [CHANGELOG.md](CHANGELOG.md).

## Name and trademark

- The maintainers manage the project name and logo.
- Forks and redistribution are free under the Apache-2.0 license, which asks redistributors to pass on the attribution in [NOTICE](NOTICE) and grants no right to the project name or logo. Please do not publish packages under the same name in a way that could be mistaken for the official release.
