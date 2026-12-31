# Compass PortableApps Builder b1r12

This Windows x64 builder is based on the working b1r9 LongPathFix release. It keeps one active profile in `CompassPortable.vl/Data/Profile` and one verified managed backup under `Data/Checkpoints`. It skips the browser caches listed in [the backup rules](docs/PORTABILITY.md#what-gets-backed-up). It never empties the live cache. The installer choices, optional flags, updater rule and AppID are unchanged.

## Upgrade from b1r9

1. Close Compass and keep a verified copy of your working b1r9 folder on another drive. The old backups can contain private browser data. Keep the copy private.
2. Extract this kit into your builder repository. Include `.github/workflows`, commit the changes and push. Keep your repository's `.git` folder.
3. In GitHub Actions run **Build Compass PortableApps**. Use your usual flag settings. Leave Publish and Prune off during testing. An installer-only run would reuse the previous launcher.
4. Download the `compass-portableapps` artifact. Use the new b1r12 installer for the correct `CompassPortable.vl` folder after verifying your backup. Alternatively extract the inner browser ZIP in a separate location and copy Data before first launch. Avoid copying old checkpoints to the new folder if you have already archived them on another drive.
5. Open the new `CompassPortable.exe` directly. Right-click it and check Properties → Details for **Compass Portable (VL) Launcher b1r12** if you have several downloads. Make sure the PortableApps menu opens that copy.

## Reclaim space

When recognized older backups are present, the launcher asks once whether to replace them. Choose **Yes** only if you have saved everything you want from those copies elsewhere. After it verifies a new space-saving snapshot of your current profile, the launcher **permanently removes the approved older copies**. You lose those older restore points on this drive. Choose **No** to leave them in place. See [the storage guide](docs/TROUBLESHOOTING.md#running-out-of-space) for insufficient space or old partial folders.

The first copy needs temporary free space. Later Compass upgrades and optional flag changes automatically replace the last unchanged managed backup after verifying a new one. Opening the same version again with the same flags does not create a backup. GitHub's Prune setting affects releases only.

The launcher uses .NET Framework 4.8, which comes with Windows 11. It uses extended path syntax internally for the file scan and backup. Compass itself receives ordinary drive paths. A short package location still helps Explorer, installers and browser components with separate path limits. The builder extracts the verified stable upstream mini-installer without running setup. The existing Windows update-feed restriction remains in place. See the [updater review](docs/SOURCE-AUDIT.md#b1r9-windows-updater-review).

## GitHub Desktop setup

1. Create or open your independent repository in GitHub Desktop. Keep it public if you prefer free standard runner minutes. Do not fork Compass.
2. Extract this complete kit into the repository root, replacing existing files (never delete `.git`). Ensure `.github/workflows` is included.
3. Commit and push. On GitHub open Actions > Build Compass PortableApps > Run workflow.
4. Select `custom-nsis` (default), `official`, or `both`. Optional flags default off. Keep publish and prune off on the first run; choose both engines for integration testing.
5. Download the `compass-portableapps` artifact, extract its PortableApps ZIP into a test folder or run one PAF installer. Start `CompassPortable.exe` or the PortableApps Menu entry. Do not directly run the internal browser.
6. Confirm normal browsing, `chrome://version` user-data directory, bookmark persistence, folder relocation, and reinstall data preservation. Review NOTICE.md before distributing. Once satisfied, repeat with publish enabled to publish a validation release in your public or private repository. No visibility change or PAT needed.

## Workflow settings

- `installer_engine`: custom-nsis / official / both.
- `disable_machine_id`, `disable_encryption_win`: independently optional, off by default. Forwarded as-is; Compass support unverified. Changing them can affect stored credentials. The launcher backs up the single profile before a known flag change; it never converts credentials.
- `publish`: off by default; enabled publishes a complete verified output set through the shared publisher. The upstream updater limitation is disclosed in the release title; no private-only gate.
- `prune`: off by default; retain three matching publisher-managed mutable releases when enabled. Flag/engine/build-type tag suffixes prevent collisions and protect other configurations. They do not create extra application profiles.

## Package layout and updates

Always `CompassPortable.vl/Data/Profile`, with `Data/Runtime`, `Data/Versions`, `Data/Checkpoints` and a small flags record. Use the same AppID for all builds. Back up the entire Data directory while closed. For ZIP upgrades extract into a new parent and copy Data; for PAF upgrades verify actual Data retention. See [migration and rollback](docs/PORTABILITY.md) if you used an earlier ExperimentalProfiles path. Never merge browser databases. Keep the old folder until the upgrade is verified.

Installer-only rebuild: use Actions > Installer-only rebuild and provide a same-repository full-build b1r12 Actions run ID (artifact still available) or b1r12 full-release tag. Select installer engine. The source ZIP's original optional settings are inherited. Previous revisions require their matching builder checkout; do not rebrand older ZIPs as b1r12. No browser recompilation.

## Limitations

Compass's built-in conventional installer updater is enabled in the previously audited upstream. The targeted browser DNS mapping is not a security boundary; the Chromium unsupported-flag warning remains. Direct connection required by this mitigation. Monitor upstream security updates and rebuild promptly; validation packages are not recommended for sensitive browsing. The two optional switches may have no effect and disabling encryption may weaken credential security. Windows-managed traces and machine-bound credentials are not guaranteed portable. No automatic host harvesting or unrelated process termination. Known executable paths and the package lock are used to detect conflicts, not a guarantee of orphan-process discovery. Close Compass before copying/upgrading. Public redistribution requires reviewing actual bundled licenses.

Shared pins: Portable-Package-Builder v1.1.1 (official source 3.9.26), portable-release-publisher v1.1.1. See config.json and [source audit](docs/SOURCE-AUDIT.md). Both workflows verify pinned release tags at runtime. Local checks: `python -m unittest discover -s tests -v`. Windows CI still must execute compiler preflight, actual browser smoke and selected installers. See [acceptance](docs/ACCEPTANCE.md), [validation](docs/VALIDATION.md), [troubleshooting](docs/TROUBLESHOOTING.md).
