# kcook-lab-repo

Install and update selected independent Kodi add-ons from inside Kodi. The
repository shows a catalog for your Kodi version. Kodi Lab, Kodi Agent Toolkit,
OpenCode and AI services are unnecessary for installing or using these add-ons.

## Kodi versions

The **kcook-lab-repo** installer (`repository.ai.kodi` version **0.1.1**)
selects catalogs for **Kodi 19 Matrix, 20 Nexus, 21 Omega and 22 Piers**.
Omega has the widest selection. The Piers catalog contains only the
installer. See [native installation and update results](docs/NATIVE-ACCEPTANCE.md)
for the exact Kodi builds and platforms tested.

## Repository installation

Everything in this procedure takes place inside Kodi.

1. Open **Settings → File manager → Add source**. Enter
   `https://kcook98765.github.io/kcook-lab-repo/` and name it **kcook-lab-repo**.
2. Open **Settings → Add-ons → Install from zip file**. If prompted, open
   **Settings → System → Add-ons**, read the warning and enable **Unknown sources**
   to install this third-party repository.
3. Select **kcook-lab-repo → repository.ai.kodi-0.1.1.zip** and wait for the
   installed notification.
4. Open **Install from repository → kcook-lab-repo**, select the category
   below, choose your add-on, and select **Install**. Kodi resolves required
   dependencies. The [source page](https://kcook98765.github.io/kcook-lab-repo/)
   also provides the installer and its SHA-256 checksum for manual verification.

## Available add-ons

These are the versions offered in the public catalogs. ALPHA and BETA identify
prereleases. Each project documents its own tested platforms, dependencies and
limitations. The [release history](https://github.com/kcook98765/kcook-lab-repo/releases)
and the feed also retain historical packages.

| Add-on | Kodi category | Matrix 19 | Nexus 20 | Omega 21 | Piers 22 |
| --- | --- | --- | --- | --- | --- |
| [TV Guide Fullscreen](https://github.com/kcook98765/script.tvguide.fullscreen) (`script.tvguide.fullscreen`) | Program add-ons | 0.1.1 BETA | 0.1.4 BETA | 0.1.4 BETA | — |
| [Tessera Hub](https://github.com/kcook98765/script.tessera.home) (`script.tessera.home`) | Program add-ons | — | — | 0.1.10 ALPHA | — |
| [Aura](https://github.com/kcook98765/skin.aura) (`skin.aura`) | Look and feel → Skin | — | — | 2.2.0 BETA | — |
| [Channels DVR Hub](https://github.com/kcook98765/script.channelsdvr.hub) (`script.channelsdvr.hub`) | Program add-ons | — | — | 0.2.0 ALPHA | — |
| [Tastemade](https://github.com/kcook98765/plugin.video.tastemade) (`plugin.video.tastemade`) | Video add-ons | — | — | 0.1.0 | — |

On Kodi 21 Omega, choose **Install from repository → kcook-lab-repo → Program
add-ons → Tessera Hub** to use the standalone tile canvas with your current
skin. The original Tessera skin and its companion are retired from active
distribution. [Tessera Hub installation and use](https://github.com/kcook98765/script.tessera.home#install) ·
[Historical Tessera skin and companion release](docs/releases/tessera-0.8.7-alpha.md)

Matrix still offers TV Guide Fullscreen 0.1.1 BETA. A Matrix startup failure
blocks qualification of the newer Beta on that lane.
[Matrix investigation](https://github.com/kcook98765/script.tvguide.fullscreen/issues/82)

## Updates and troubleshooting

- If a version is missing, check your Kodi major version against the table.
  In the Add-on browser, open the side menu and select **Check for updates**.
  Reopen the add-on's information page and use **Update** if Kodi offers it.
  Kodi's **Settings → System → Add-ons** controls automatic updates.
- If Kodi cannot browse the source or see the ZIP, check the exact HTTPS
  address, your device's connection, and the **Unknown sources** setting.
  The File manager source is the HTTPS address above. The GitHub Releases
  pages provide downloads and release notes.
- If Kodi reports a missing dependency, check that the relevant repositories,
  including the official Kodi repository for its dependencies, are enabled.
  For behavior or provider questions, use the add-on's project link. For
  installer or catalog problems, include your Kodi version, platform, add-on
  ID and version in the [repository issue tracker](https://github.com/kcook98765/kcook-lab-repo/issues).

## For developers and maintainers

kcook-lab-repo distributes selected public add-ons. Kodi Lab uses its own
private development package feed, and Kodi Agent Toolkit can be used
independently. Distribution here and submission to the
[official Kodi repository](https://kodi.wiki/view/Submitting_Add-ons) are separate
processes.

See [contributing and local verification](CONTRIBUTING.md),
[release and approval procedures](docs/RELEASE-WORKFLOW.md),
[hosting](docs/HOSTING.md), and the
[publication and rename record](docs/REBRANDING.md). The installer ID remained
`repository.ai.kodi` when the repository was renamed.
