# Compass PortableApps Builder b1r9

Independent Windows x64 packaging for Compass. This update addresses the launcher’s 248/260-character path error when an existing profile contains deep folders or the backup path grows during an upgrade. All builds use **CompassPortable.vl/Data/Profile**. No system registry changes, extra profile, VM or new workflow option are needed.

## Updating from b1r8

1. Close Compass. Keep a complete backup of the old portable folder, including Data, version records, hidden files and any unfinished backups. A separate copy protects you if the browser updates a database on first launch.
2. Extract the builder ZIP into your **builder repository**. Keep its hidden .git folder. Commit and push all changed files including the new test in tests.
3. Run **Build Compass PortableApps** with the same optional settings as before. Leave Publish and Prune off for this test. Installer-only rebuilding reuses a launcher and cannot apply this fix.
4. Extract the resulting portable ZIP to a new, short location, for example D:/Test/CompassPortable.vl. Copy your complete old Data folder into the fresh package before opening it. Keep the old copy intact. See [copy help](docs/TROUBLESHOOTING.md) if Explorer complains.
5. Start CompassPortable.exe, check your bookmarks and spaces, close and reopen. The first upgrade may take time while the launcher copies and verifies your profile. If it fails, check the newest entry in Data/launcher-errors.log.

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

Installer-only rebuild: use Actions > Installer-only rebuild and provide a same-repository full-build b1r9 Actions run ID (artifact still available) or b1r9 full-release tag. Select installer engine. The source ZIP's original optional settings are inherited. Previous revisions require their matching builder checkout; do not rebrand older ZIPs as b1r9. No browser recompilation.

## Limitations

Compass's built-in conventional installer updater is enabled in the previously audited upstream. The targeted browser DNS mapping is not a security boundary; the Chromium unsupported-flag warning remains. Direct connection required by this mitigation. Monitor upstream security updates and rebuild promptly; validation packages are not recommended for sensitive browsing. The two optional switches may have no effect and disabling encryption may weaken credential security. Windows-managed traces and machine-bound credentials are not guaranteed portable. No automatic host harvesting or unrelated process termination. Known executable paths and the package lock are used to detect conflicts, not a guarantee of orphan-process discovery. Close Compass before copying/upgrading. Public redistribution requires reviewing actual bundled licenses.

Shared pins: Portable-Package-Builder v1.1.1 (official source 3.9.26), portable-release-publisher v1.1.1. See config.json and [source audit](docs/SOURCE-AUDIT.md). Both workflows verify pinned release tags at runtime. Local checks: `python -m unittest discover -s tests -v`. Windows CI still must execute compiler preflight, actual browser smoke and selected installers. See [acceptance](docs/ACCEPTANCE.md), [validation](docs/VALIDATION.md), [troubleshooting](docs/TROUBLESHOOTING.md).
