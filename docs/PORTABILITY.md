# Portability design and data protection

This application is a full Chromium fork. The builder extracts the release mini-installer as an archive; it never executes upstream setup. Original browser binary layouts are preserved. The compiled x64 .NET Framework launcher obtains its root relative to its own location and passes Chromium's user-data and disk-cache switches. The launcher is a separate independent executable, not a renamed script. It keeps Chromium's security sandbox intact and retains default credential encryption when both options are off, makes no registry or global security changes, and does not use Chrome++ or DLL injection.

```
CompassPortable.vl/
  CompassPortable.exe
  help.html
  App/AppInfo/appinfo.ini
  App/AppInfo/appicon.ico, appicon_16.png, appicon_32.png, appicon_128.png
  App/AppInfo/Launcher/CompassPortable.ini
  App/Compass/                     # unchanged extracted browser layout
  App/portable-build.txt           # version, executable, updater disposition, flag variant
  App/DefaultData/                 # empty
  Data/                            # no personal files in distributed ZIP
  Other/Source/                    # launcher source, notices and provenance
```

Runtime directories inside Data:
- `Profile/`: Local State, per-profile settings, databases, history, extensions, spaces, sidebar, and cache. `PortableCache/` is within the profile. All these are preserved as a tree, not harvested individually.
- `Runtime/`: TEMP/TMP for the launched processes. Never automatically deleted; may contain sensitive data.
- `Versions/`: append-only started-version markers. Old or incomplete marker triggers safe rejection rather than deleting the profile.
- `Checkpoints/`: before a newer upstream version first launches, a full copy of the existing Profile is made into a uniquely named `.partial` folder, each file is hash-verified, including nested empty directory trees; the directory is renamed only on success. Existing checkpoints are never overwritten or auto-pruned. No guarantee of power-failure durability; keep independent backups.
- `launcher.lock`: held with exclusive sharing while browser processes from this package are active. If a launcher crashes, the next launch checks executable ownership using WMI and refuses if that package is still running. No unrelated processes are killed.

A full profile backup can be large. Allow adequate disk space. Failed backups leave partial copies for manual review and prevent a new version from starting. The checkpoint is a profile copy, not a backup of all Data or external downloads. Same-upstream builder revisions require a manual whole-Data backup before changing packages. Do not copy an active browser profile. Browser downloads intentionally saved outside the profile, OS notifications, Windows jump lists, credential services and other OS-managed traces are not automatically relocated. App-specific host traces or registry writes outside the known snapshot roots have not been ruled out. Do not set Compass as the default browser, install services, add OS startup integration, use native messaging, or import another installed browser profile during initial testing.

## Safe ZIP upgrade (side-by-side, no destructive cleanup)

1. Close all windows and ensure no Compass process from this portable copy remains. Back up the entire old folder and Data to a separate secure location. Do not use cloud synchronization of a live profile.
2. Extract the new ZIP into a **different** parent folder. Check AppID, upstream version, builder revision and SHA-256. Keep the same root AppID under the new parent. Do not extract over an old App directory; stale Chromium version directories can break upgrades.
3. Copy the complete old `Data` tree into the new package's empty `Data` directory (including empty directories); never copy old App binaries, Other or launcher metadata. Verify the copy and retain the old folder unchanged. Use e.g. robocopy `/E /XJ /R:1 /W:1` on closed, verified paths. Return codes 0–7 are nonfatal but still check hashes and file/directory counts. Never use `/MIR` on user data.
4. Launch from the new folder only after all acceptance gates are met. The launcher checkpoints the profile before a newer upstream release opens it. Test data persistence before removing the previous folder. For the current experimental candidate use disposable test Data only.

## Installer upgrades

Close the launcher and all its children before installation. Both shared engines are configured to replace App/Other and preserve Data; actual clean install, reinstall and upgrade tests are mandatory before adoption. Do not place user files in App or Other, since those are replaceable. Use the same AppID destination for both engines; never install over an official unrelated package. Back up Data first. Do not assume the installer can check every process or recover an interrupted upgrade. Do not use arbitrary installer flags; follow the installer UI in a separate test folder for validation.

## Legacy migration / rollback

No older Compass independent package has been verified. Do not automatically rename any other app. If an older independently owned copy exists, inspect its AppID and provenance, back up the complete source folder, and copy only its known profile/Data tree into a new separate independent package. A profile without this launcher's ledger is intentionally refused. After verifying ownership, exact prior upstream version and backup, create `Data/Versions/YYYYMMDD.HHMM.started` with the prior version text and no newline (PowerShell `Set-Content -NoNewline -Encoding ascii`). Never create markers to bypass a downgrade guard; this is only for explicit migration of a known prior version. If profile provenance is uncertain, leave the existing package untouched.

Do not open a newer profile with an older Chromium build. Restore the pre-upgrade full Data backup with its matching old binaries into a separate copy, and test before changing anything. Built-in checkpoints are profile-only; restore the matching version ledger from the full backup, not by deleting markers to force an older build. Rollback cannot be guaranteed after profile/schema migration. Windows DPAPI and potentially app-bound encryption may prevent cookies, password records and login sessions from roaming between machines or Windows accounts. Do not disable encryption on a real profile. Use upstream sync or supported export where appropriate after production safety is established.

## Updater blocker

Stable v20261201.2033 enables a custom Windows installer updater. b1r3 and b1r4 allow interactive online tests without adapter detection. For updater-enabled releases, the launcher uses `--host-resolver-rules=MAP updates.compassbrowser.org ^NOTFOUND` and `--no-proxy-server` (direct connections). The known feed is checked against the upstream source during resolution; changes fail closed. This rule is limited to this browser process, not a security boundary, and may be ineffective under managed policies or other networking paths. The warning is acknowledged once per upstream version in Data (valid b1r3 acknowledgement reused by b1r4); the marker is not production acceptance. The CI smoke still maps all hostnames to a resolution failure and uses headless about:blank. Neither rule is a network sandbox. No firewall, hosts file, OS policy, global updater or encryption changes. Do not use on a proxy-dependent network or with real credentials. Check for host installation or updater activity; stop on unexpected behavior.

Validation release publication is supported in both public and private repositories from b1r6; this is not approval for daily use. The warning from Chromium remains intentional, and upstream security releases must be monitored manually. A production implementation requires a verified upstream portable distribution with `compass_enable_win_updater=false` (or an upstream-supported portable runtime switch, in which case this builder must be adapted and reviewed). The current adapter recognizes only the audited source flag and source layout; it does not pretend that DNS manipulation disables the application updater reliably. A full source build with that GN setting is technically viable on a sufficiently provisioned machine, but this kit intentionally does not compile Chromium on a standard GitHub Free Windows runner. No source-build fallback has been implemented. A change in upstream update architecture needs manual review. User-facing security updates must be maintained through the independent releases once the blocker is resolved.

TraceGuard harvesting is intentionally omitted: the audited persistent spaces/sidebar state lives in the redirected profile, and speculative harvesting from host folders would risk unrelated browser data. Known-directory snapshots and App write detection in CI are checks, not cleanup. Any actual external writes require source-based remediation rather than broad deletion or recovery. Empty directories are preserved directly and during checkpoint copies.

## b1r5 experimental option isolation

The unchanged secure-default `m0e0` configuration uses the paths above. `m1e0`, `m0e1`, and `m1e1` each use a separate `Data/ExperimentalProfiles/<variant>` state root, including Profile, Versions, Checkpoints, Runtime and a first-use acknowledgement. All still share the original package lock. This prevents silent changes to the default profile or other variants. The flags are merely forwarded, never implemented through patches or decryption. The effect on Compass is unverified. Keep experimental profiles disposable and never copy credentials into them. Back up all Data before replacing the package. The same AppID is retained; install variants into different parent directories for side-by-side testing. Switching back to default selects the original profile.
