# Windows acceptance checklist — b1r12

The first full build uses `publish=false`; choose `both` to validate the two shared engines. A successful build is not production acceptance. Keep screenshots and a test log with the exact upstream tag, commit, binary SHA, builder revision, build_id, compiler, runner and Platform version.

## Storage test on a disposable copy

Use a separate copy of the b1r9 installation with non-sensitive data. Close Compass before each upgrade. Verify the b1r12 file description in Properties. If the cleanup message appears, test No first. Confirm the old folders remain. Remove only keep-legacy.txt in the disposable copy and relaunch. Approve cleanup after saving a separate backup. Check that one new vl- directory and its receipt exist and the old approved directories are gone. Reopen and verify the same backup remains. Confirm normal bookmarks, extensions and spaces. Never test deletion on the only copy of a profile.

## Automated checks in CI

- [ ] C# preflight covers the b1r9 and b1r8 folder names, approval and refusal, insufficient space, unrelated contents, changed backups and a failed copy.
- [ ] The packaged launcher runs twice with simulated flag history in a disposable copy, replacing the previous verified backup. It then restarts with unchanged settings. Only one managed backup and receipt remain. It omits PortableCache, preserves Local State and retains a long file and empty folder.
- [ ] Build record includes checkpoint_rotation, portable_cache_excluded and managed_backups_retained equal to 1.
- [ ] Both shared tags resolve to the pinned immutable commits.
- [ ] Actual C# source-only preflight compiled before browser download.
- [ ] Long-path C# preflight exercises the real checkpoint code with a path longer than 300 characters, nested empty directories, a locked source file and a successful retry. Check the test output before trusting the backup.
- [ ] Stable Windows x64 release and SHA-256 verified.
- [ ] Archive extraction safe and browser PE, DLL and resources discovered.
- [ ] Actual C# launcher compilation and original icon extraction.
- [ ] Actual headless browser execution with portable Local State and Preferences.
- [ ] App contents unchanged during first smoke, known host directory snapshots unchanged.
- [ ] Second launch from relocated folder, sentinel file and nested empty directories preserved.
- [ ] The launcher with the upstream icon opens a relocated profile containing a long path. Its measured directory length exceeds 300 in smoke.json.
- [ ] ZIP manifest, CRC, SHA-256, AppID, metadata and no personal Data validated.
- [ ] Both shared PAF engines produce distinct validated packages with provenance.
- [ ] Installer-only workflow accepts original ZIP and reproduces selected output type without compiling the browser.

## Manual tests not provided by headless CI
1. With network active, start the launcher from a fresh disposable test folder. No VM required for basic tests. Do not use the internal browser EXE. Visit a normal website, then open https://updates.compassbrowser.org/stable.json (expect a name-resolution failure). If the feed loads or an installer runs, close Compass and report the result. Do not use a required proxy, real credentials, or a valuable profile. This test alone does not prove updater isolation.
2. Verify `chrome://version` paths and command line (`--no-default-browser-check`, `--disable-breakpad`); presence is not proof of crash-reporting behavior. Verify spaces, pinned tabs, sidebar folders, settings, bookmark persistence, local HTML, and restart. Inspect App before/after for user state. Test normal close, background process exit, concurrent same-folder launch refusal, crash of launcher with browser still running (check for known owned processes; do not assume unknown orphans can be detected), abnormal browser termination and reopen.
3. On a test PC or disposable VM, use Procmon filtered by package executable path plus child process tree and capture registry/filesystem writes before launch, during and after shutdown. Review `%LOCALAPPDATA%`, `%APPDATA%`, `%PROGRAMDATA%`, temp, registry, scheduled tasks and services. Compare against your recorded pre-launch baseline. Avoid testing alongside an installed Compass browser. Never delete unrelated files. No production approval if unexplained application-owned writes appear. OS-managed logs and Windows security traces must be retained.
4. Move the closed folder to a different drive letter and path containing spaces. Verify settings and empty directories. Do not claim cross-machine credentials work. With throwaway data, force an upgrade to a newer verified version when available, confirm checkpoint contains all files and nested empty directories, and verify a lower version is rejected. Interrupt a checkpoint only in a disposable test copy and confirm no source data deletion and safe refusal/retry.
5. Test both installer engines independently: clean install into `PortableApps/CompassPortable.vl`, reinstall, then upgrade with previous independently built package. Seed nonempty and nested empty directories in Data; compare hashes and directory lists. Confirm obsolete App version files replaced without touching Data. Test running-app refusal and install cancellation. If a second upstream version is unavailable, reinstall test only; upgrade remains unverified. Check both output identities and installer provenance. Installer signatures may be absent, unlike some upstream binaries.
6. Use the current PortableApps Platform, refresh icons, verify `Compass Portable (VL)` is visible and starts the intended launcher, verify exact .vl directory/AppID for both installers. Test updater against an official package if Compass becomes officially distributed, and verify unrelated official updates continue normally. This requires a connected test environment for Platform updater; leave the browser closed during Platform updater testing. Test official-app coexistence without sharing Data or registry changes. Platform updater isolation remains unverified until this is done.
7. Test custom root help preservation by placing valid `help.html` in the repository root and rebuilding. For official preflight, deliberately remove staged help in a throwaway integration run; expect `OFFICIAL_HELP_MISSING` from shared packager. Restore file before future builds. Do not bypass this check.

## Validation publication (public or private; optional)

Verify normal launch, settings persistence and a disposable-profile reinstall first; review redistribution permissions including bundled third-party terms. Select `publish=true`, preferably `prune=false` on the first run. The workflow accepts either visibility, requires a complete output set and unused tag, and runs publisher dry-run followed by publication. Candidate titles end ` - Validation build` and use the prefix `portable-rc-<variant>-portableapps-<engine>-<full or installer-only>-v`. These are ordinary releases, not GitHub prereleases, and GitHub can mark them Latest. Public repositories expose the releases and Actions artifacts. When requested, pruning uses the same exact prefix and keeps three managed releases, including the active release, subject to immutable/legacy protections. No production acceptance record is created or implied.

For the actual updater path, observe the About-page check in a disposable test copy and stop on unexpected installer activity; a failed check or failed navigation is evidence only. The original updater remains compiled in. Avoid using valuable data.

## Production release gate (currently blocked)

The current upstream sets `compass_enable_win_updater=true`. No acceptance JSON can override that check. Do not edit the gate to label the current updater-enabled binary as production. Validation publication is separate and independent of repository visibility. Once a genuinely updater-disabled upstream stable binary is available and source/binary relationship is reviewed, run the full build with publish=false. Carry out all manual tests above, including online updater isolation, real upgrades for BOTH installer engines, cross-drive and full runtime traces. Confirm distribution rights, bundled third-party licenses, trademark/installer branding, and rollback constraints. Then create `production-acceptance.json` at repository root with the exact `build_id` from the successful test and the following keys set to true only for actually passed tests: `updater_isolation`, `platform_identity`, `both_installer_upgrades`, `runtime_portability`, `redistribution_review`, `rollback_review`. Commit your supporting test evidence before running the production workflow. Note that committing new evidence files changes the builder fingerprint; maintain evidence externally or add evidence before the tested run. The acceptance JSON alone is excluded from the fingerprint. Runner/toolchain changes can also require revalidation. Never create a false acceptance record.

Run full build with publish=true only after these gates pass. The shared publisher runs dry-run, then production publishing with checksum validation. It never changes repository visibility. Pruning is off unless explicitly selected. If a tag is already present, the builder refuses a duplicate production build; do not overwrite old releases. Bump revision deliberately after reviewing changed inputs. No automatic shared action updates.

## Optional flags (only if enabled)
Run each desired combination with publish=false in a separate disposable folder. In chrome://version inspect the two flags and Profile Path. Check that every combination uses Data/Profile; test each in a separate extracted test folder. Verify backups before changing flags in the same test folder. Restart and relocate the package; check the canonical profile's disposable bookmarks and empty-directory sentinel. Reinstall the same combination and verify Data remains. Passing these checks proves forwarding and canonical storage, not actual machine-ID or encryption behavior. Never use real credentials. No production publishing for experimental flags.

### Process ownership regression
Verify the Windows preflight reports `Windows ownership probe tests passed`, then both smoke copies complete. Confirm the launcher does not interfere with a separate Compass installation and refuses a conflicting instance in the same portable folder. Unknown unrelated processes must not block startup. If a known process is still running, close it normally; check for orphaned processes after an abnormal launcher exit. Do not bypass the smoke test.
