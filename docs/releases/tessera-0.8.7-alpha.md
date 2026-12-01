# Tessera Skin 0.8.7 ALPHA for Kodi 21 Omega

**Historical release.** The original Tessera skin and its companion are no longer
maintained and have been removed from the active repository catalog. The
original release notes below document distribution at the time of release.
For current installation instructions, see
[Tessera Hub](https://github.com/kcook98765/script.tessera.home).

**Your media, your mosaic**

Tessera Skin (`skin.tessera`) turns Kodi Home into an interactive media canvas. This is the first
experimental ALPHA for Kodi 21 Omega. Kodi displays the numeric version 0.8.7.

## What you can do

- Arrange and resize tiles directly with a directional remote, including moves
  between connected home pages.
- Add movies, shows, actors, favourites and smart playlists. Use **Add to Tessera**
  from supported Kodi library items. Browse living and collection tiles.
- Start with a page template or theme. Preview artwork, choose custom backgrounds
  and foreground icons, adjust independent appearance layers, cancel, or Undo.

## Install or upgrade

1. Close Kodi and back up your Kodi profile, including its add-on data.
2. [Install or update kcook-lab-repo](../../README.md#repository-installation)
   and refresh its catalog if needed.
3. Choose **Install from repository → kcook-lab-repo → Look and feel → Skin →
   Tessera**. Kodi installs Tessera Skin Companion (`script.tessera.layout`) automatically. Kodi displays the companion as **Tessera Home**.
4. Activate Tessera under **Settings → Interface → Skin**. When upgrading from
   an older Tessera build, switch to Estuary before installing and reselect
   Tessera afterwards. Existing layouts and imported artwork are kept.

If you need to stop using Tessera, switch to Estuary. To restore an earlier
layout, close Kodi first and restore the profile backup. Reinstalling earlier
add-on code is a separate step.

For a manual installation, use the versioned install ZIPs and checksums in
the [0.8.7 ALPHA release](https://github.com/kcook98765/kcook-lab-repo/releases/tag/tessera-omega-0.8.7-alpha).
Install the companion first. The [standalone Tessera Home](https://github.com/kcook98765/script.tessera.home)
add-on (`script.tessera.home`) is the alternative for users who want to keep
their chosen skin.

## Qualification and limitations

The exact published pair passed a clean install from the live repository and
a cold-start and layout-persistence check on managed Linux Kodi 21.3. In the
separate staged upgrade from 0.8.5, the layout and imported artwork were
preserved. [Native qualification](https://github.com/kcook98765/kcook-lab-repo/issues/18#issuecomment-7295277635)

- Native qualification covers Linux Kodi 21.3 Omega. Android TV, NVIDIA Shield
  and physical remotes remain untested. Kodi 22 Piers has only static checks
  and is outside this catalog.
- PVR and some media sources have incomplete coverage.
- Some appearance adjustments use fixed steps. Appearance changes are staged
  one at a time. Small-tile typography can be hard to read at TV distance.

## Support and source

Report Tessera behavior in the [Tessera skin tracker](https://github.com/kcook98765/skin.tessera/issues).
Use the [distribution tracker](https://github.com/kcook98765/kcook-lab-repo/issues)
for catalog or installation problems. Include your Kodi version, platform,
input method, and what you saw. Remove private information from any evidence
you attach.

Install packages contain the Python and XML sources. The ALPHA prerelease also
includes complete source archives with the build and test materials. Exact
source is pinned by the candidate tags, with the original licenses and artwork
and Estuary attribution.

- [Skin 0.8.7 candidate source](https://github.com/kcook98765/skin.tessera/tree/candidate/0.8.7)
- [Layout companion 0.8.7 candidate source](https://github.com/kcook98765/script.tessera.layout/tree/candidate/0.8.7)
