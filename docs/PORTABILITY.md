# One portable profile — b1r12

The launcher resolves its paths relative to CompassPortable.exe. All four workflow flag combinations use **Data/Profile**. Data/Versions tracks Compass releases and Data/profile-flags.txt records the selected flags. Retain both with the same profile. Browser support for the optional switches is unverified. Changing encryption options can make credentials unreadable or reduce security. There is no credential conversion.

## What gets backed up

The launcher makes a snapshot before a newer Compass release or a change in either optional flag opens the existing profile. It can also replace older b1r8 or b1r9 backups on request. The small revision number of the builder alone does not trigger a backup.

| Location relative to Data/Profile | Backup policy |
| --- | --- |
| Root PortableCache, ShaderCache, GrShaderCache and GraphiteDawnCache directories | Skip the contents and the cache directories |
| Cache, Code Cache, GPUCache, DawnWebGPUCache and DawnGraphiteCache directly under Default, Profile followed by a number, Guest Profile or System Profile | Skip these directories only |
| Root files DevToolsActivePort, SingletonLock, SingletonCookie and SingletonSocket | Skip these session files |
| Everything else in the profile | Preserve supported files and nested empty folders, including Local State, Preferences, Bookmarks, History, Network, Cookies, Sessions, Login Data, IndexedDB, extension data, local storage and Service Worker/CacheStorage |
| Data/Runtime | Temporary workspace outside the profile. Never included |

Files named *.tmp or *.crdownload outside excluded caches remain in the backup. A folder called Cache under an extension or a download is preserved. New or unfamiliar storage stays included by default. The launcher does not clean the active profile. Links or reparse points in the profile still stop the safety scan. Backup size depends on what the browser stores.

## Keeping one backup

The active profile stays in place. The launcher checks available space against the included file lengths plus 1 MiB before copying. Allocation overhead and other programs can require more space. It copies into a new `.partial` folder and checks each source and destination file with SHA-256. It checks the folder contents again before committing. A completed snapshot has a name like `vl-YYYYMMDD.HHMM-<12 hex characters>` and a separate `.sha256` receipt. The receipt is a launcher-specific digest over the folder name, relative paths, directory entries and file hashes. It is an integrity check, not a signature.

Only after verification, receipt creation and recording the launch settings can older snapshots be retired. Each older managed backup must still match its receipt. User edits, missing receipts, links, incomplete profile structure, read-only items or failed checks can leave extra folders. An incomplete copy never replaces the previous good backup. A retry uses a fresh name. Stale backups are considered at the next successful rotation. The launcher never imports an old backup over your active profile.

## Older backups

The older launcher had no receipts. The desktop launcher checks the original folder naming convention, a corresponding validated Compass version entry, a nonempty Local State and a Default or numbered profile with Preferences. These checks cannot prove the backup is unchanged. Approval applies to all the matching older folders, including anything you added inside them. Only approve if you have verified a separate copy. Selecting No records `Data/Checkpoints/keep-legacy.txt`. New managed backups still rotate.

Unknown folders, unapproved old backups, incomplete `.partial` folders and interrupted `.retiring` folders are excluded from automatic removal. The launcher uses individual file removals and removes only empty directories. A failed cleanup is logged to Data/checkpoint-cleanup.log when possible. If cleanup fails partway through, a .retiring folder can be incomplete. Keep the latest verified checkpoint and inspect leftovers before removing anything manually.

The package lock prevents two normal launchers from using the same folder concurrently. The launcher waits for the browser and checks known owned executable paths; inaccessible unrelated processes do not block launching. An unknown orphan process may escape detection: close browser windows and confirm exit before copying or updating, particularly after a launcher crash. Never start the internal browser directly. No WMI-wide scans, killing processes, registry changes, injection or post-exit harvesting. Windows-managed traces, downloads intentionally saved externally, and machine-specific encrypted credentials are not guaranteed portable. Unverified host storage remains a limitation.

## Long profile paths

The launcher scans application and profile files using extended Windows paths. It still supplies a plain absolute path for the browser, cache and temporary folder. It checks each directory for links before descending. On an upstream upgrade or flag change, it creates a new .partial folder under Data/Checkpoints, copies all included files and empty directories, and checks SHA-256 before renaming the backup. A failed copy stops the launch before the new version or flag selection is recorded. A retry starts a fresh copy. Keep earlier .partial folders until the complete data has been verified. Allow free space for the next backup alongside the previous copy.

Windows and the drive can still impose limits on a single file name. Other programs, including Explorer, can have independent limits on paths. Use a short installation folder when possible. The launcher does not change Windows long-path policy.

## Normal upgrade
Close Compass; back up the entire old folder. Extract the new ZIP into a different parent and copy the complete Data tree into the new empty Data folder (including hidden files and empty directories). Do not copy old App binaries over new ones. Verify the copy, launch the new launcher, check settings and retain the original until satisfied. PAF reinstalls should preserve Data; verify each engine before trusting it with valuable data. For an upstream downgrade restore the matching earlier package and complete Data backup into a separate folder; do not open a newer profile in an older browser. Checkpoints do not guarantee database rollback compatibility.

## Restore a profile from b1r5–b1r7
If your current profile is already Data/Profile, simply copy the complete Data folder as above. Do not combine it with another profile.

If you used Data/ExperimentalProfiles/m1e1/Profile (or m1e0 / m0e1):
1. Close every Compass window. Copy the entire old portable folder to a separate backup location. Leave it untouched.
2. Extract b1r12 into a new parent folder. In its empty Data folder, **copy**, not move, the chosen old variant's `Profile` and `Versions` directories directly into Data. This preserves the browser's version ledger. Optionally copy the corresponding `Checkpoints` and `Runtime` directories if you need those records. Do not overwrite another profile or ledger; do not merge profiles. The chosen variant's profile must have the original matching Versions ledger. If it is missing, keep the backup and resolve provenance before launching (the launcher refuses nonempty untracked profiles).
3. Use the same optional flag selections as the old package. For m1e1 both flags are on; m1e0 only machine ID; m0e1 only encryption. The original secure configuration is m0e0, both off. b1r12 may create an extra checkpoint on first launch with nondefault flags; this is harmless. Keep a separate original copy if changing flags later.
4. Start CompassPortable.exe and check chrome://version, spaces, settings, bookmarks and restart. Confirm the path is Data/Profile. Keep all former variants in your old backup; no automatic migration or deletion. If you want to switch to a different former profile, repeat in a separate clean package; never combine databases.

## Updater and release notes
The launcher uses the previously working targeted update-feed DNS restriction (`updates.compassbrowser.org`), plus direct connections. It does not change Windows networking. Chromium shows its intentional unsupported-flag security warning; it is not suppressed. A failed browser navigation to the feed is evidence only, not proof of internal updater isolation. Monitor upstream security updates and stop testing if a conventional installer starts. Use non-sensitive test data. Updater-enabled and unverified flag builds remain validation releases; both repository visibilities are allowed. Flag-specific filenames/tags are only collision prevention. They do not change the AppID, launcher name or profile path. No VM or offline restriction for GUI use. CI headless smoke uses a separate wildcard DNS restriction only in its disposable folder.
