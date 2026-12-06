# Contributing

Develop each add-on in its own source repository. This repository accepts
distribution infrastructure and explicitly reviewed release inputs. An issue or
pull request does not authorize a release, merge or change to another project.

## Local verification

Use Python 3.12 and the standard library for the production build and unit tests.
The documented production toolchain used Python 3.12.3 and zlib 1.3. With the
reviewed inputs available, run:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/repository.py build --profile production
python3 -B scripts/repository.py verify --profile production
python3 -B scripts/audit_candidate.py --profile production
python3 -B scripts/qualify.py --profile production
python3 -B scripts/check_publication.py
```

This prepares `dist/production/site/`, `dist/production/release-assets/`,
`SHA256SUMS` and a hash-bound dry-run `release-plan.json`. Only an explicitly
approved operator may promote the verified site to `gh-pages`. Never deploy
`dist/fixture/`. See [agent integration](docs/AGENT-INTEGRATION.md) for fixture
qualification and matching static-validation evidence. The optional fixture gate
uses Kodi Agent Toolkit at commit
`552b0b949220f2d545ab42a7f27d1826a535c686`; its Nexus validation is not acceptance
on other Kodi versions. Keep warnings and native-testing limits in reviews.

Do not commit generated catalogs, ZIPs, incoming review evidence, local agent
profiles, credentials, session history or runtime caches to `main`. Fixtures are
MIT test source only; they must never reach Pages or Releases. Keep installer
source under `packages/repository.ai.kodi/` synchronized with the generator.
Published id/version pairs are immutable: change runtime bytes only with a new
version and retain previous downloads.

For an add-on release, supply the source commit, rights, explicit runtime file
hashes, reproducible ZIP, per-lane dependencies, static and separately authorized
native evidence. Follow [the release workflow](docs/RELEASE-WORKFLOW.md).
For the first release of a single add-on that uses only Kodi core dependencies,
see [single add-on release verification](docs/INDEPENDENT-ADDON-RELEASES.md).
That verifier checks only the proposed change against a pinned Pages baseline;
it does not deploy it or waive review of the new package.
Publication remains an operator action after user review of the exact artifacts.
The [approval contract](docs/APPROVAL-CONTRACT.md) covers strict v1/v2 approvals,
v3 unofficial integrations with any expiring exact-artifact owner-risk exception
for unverified provider authorization, and the separate initial-release
runtime-coverage exception. Those exceptions require the recorded limits,
independent verification and owner approval applicable to the exact artifact.
They confer neither provider authorization nor legal clearance.

See [architecture](docs/ARCHITECTURE.md), [hosting](docs/HOSTING.md),
[monitoring](docs/MONITORING.md), [source references](docs/SOURCES.md)
and [native agent readiness](plans/MANAGER-READINESS.md).

Report suspected leaked credentials privately to the owner through an available
private channel. Do not include secrets or private Kodi configuration in issues.
