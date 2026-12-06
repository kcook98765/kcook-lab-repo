# kcook-lab-repo

Install and use the add-ons directly in Kodi. The [Kodi source page][source]
lists the current installer, its checksum, and the add-ons available for each
Kodi version.

## Repository installation

1. In **Settings → File manager → Add source**, enter
   `https://kcook98765.github.io/kcook-lab-repo/` and name it **kcook-lab-repo**.
2. In **Add-ons → Install from zip file**, open **kcook-lab-repo** and select the
   installer ZIP. If prompted, read the warning before enabling **Unknown sources**
   in **Settings → System → Add-ons**.
3. In **Install from repository → kcook-lab-repo**, choose an add-on and select
   **Install**. See the [Kodi source page][source] for add-on categories.

## Updates and troubleshooting

- If a version is missing, compare your Kodi version with the [current catalog][source],
  then use **Check for updates** from the Add-on browser side menu.
- If Kodi cannot see the installer, check the exact HTTPS source URL, the
  device connection, and the **Unknown sources** setting.
- The [Kodi source page][source] links to each project's source and GitHub Issues.
  When the current package lists a project discussion, its card also links to
  the Kodi Forum for community questions and feedback.
  For installer or catalog problems, report your Kodi version, platform, add-on
  ID, and add-on version in the [repository issue tracker](https://github.com/kcook98765/kcook-lab-repo/issues).

## Release history and maintenance

- [Release history](https://github.com/kcook98765/kcook-lab-repo/releases) and
  [historical Tessera skin and companion](docs/releases/tessera-0.8.7-alpha.md)
- [Native test results and limits](docs/NATIVE-ACCEPTANCE.md)
- [Contributing and local verification](CONTRIBUTING.md),
  [release and approval procedures](docs/RELEASE-WORKFLOW.md),
  [single add-on release verification](docs/INDEPENDENT-ADDON-RELEASES.md), and
  [hosting](docs/HOSTING.md)

[source]: https://kcook98765.github.io/kcook-lab-repo/
