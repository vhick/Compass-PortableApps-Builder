# Troubleshooting b1r9

## The launcher reports 260 or 248 characters

The b1r8 message does not identify the file. A valid path can grow by 59 characters during backup. A retry can leave another unfinished copy, so avoid repeated launches with the old launcher.

1. Close all windows of this portable copy. Keep Data/Profile, Data/Versions, Data/profile-flags.txt and Data/Checkpoints together. Never reset a profile to fix a path error.
2. Keep an untouched backup. Use the full b1r9 build and the new portable ZIP in a short folder. Leave any temporary b1r8 launcher configuration with the old copy. Copy the entire Data folder into the new, unused package before starting it.
3. If Explorer reports long paths while copying, use Windows Robocopy. Example for **Command Prompt** with Compass closed and an empty destination. Change both example locations to match yours.

```cmd
robocopy "D:\PortableApps\CompassPortable.vl\Data" "D:\Test\CompassPortable.vl\Data" /E /XJ /SL /R:1 /W:1
```

Check the copy summary. Verify that no entry failed or mismatched. Stop if there are links, skipped personal files or insufficient space. Never merge two used profiles, follow junctions, or use /MOVE, /MIR, /PURGE or /256. Keep the original folder. The launcher rejects links and reparse points.

4. Run CompassPortable.exe and wait for the copy to finish. Check chrome://version and reopen the browser to verify your settings. A .partial folder is an incomplete backup. A successful retry leaves older copies untouched.
5. The new log identifies the stage, error type, error number and last path length. If it fails, report only the newest b1r9 entry after redacting personal names or file paths. No profile or passwords are needed.

## Other issues

- **Missing compiler source:** replace the entire kit, commit launcher/Launcher.cs; absolute-path compile preflight runs before download.
- **Unexpected profile path:** use the b1r9 launcher; all choices use Data/Profile. See PORTABILITY.md to copy the selected old profile and matching ledger safely.
- **Existing untracked profile / downgrade:** preserve the complete old folder and version ledger; follow migration/rollback instructions. Never delete markers to bypass the check.
- **Close Compass / launcher lock:** close Compass normally; check Task Manager for this copy. Do not kill unrelated processes. If the launcher crashed, ensure no orphan browser remains before updating. The b1r6 global process ownership error is no longer used.
- **Unsupported flag infobar:** Chromium intentionally warns about the targeted DNS rule. Dismiss it; no global security-warning suppression. The rule is not proven updater isolation.
- **Optional flags appear ineffective:** Compass support is unverified, including when they appear in chrome://version. Use secure defaults for normal tests and backup before changes.
- **PRIVATE_RC_REQUIRED:** old workflow files are still present; replace the entire kit. Public repositories work.
- **Feed/source change / asset digest missing / unknown version:** resolver refuses unreviewed upstream changes. Preserve the previous good release and inspect the changed layout rather than bypass checks.
- **Installer failure:** inspect the shared packager logs. Valid ZIP and successful installer outputs are retained as test artifacts; incomplete releases are not published.
- **Duplicate tag:** choose publish=false to repeat a test; do not overwrite an existing release. Review and increment revision for changed builder inputs. Pruning is optional and scoped.
- **Normal websites fail on a proxy-required network:** mitigation requests direct connections; don't circumvent your organization's proxy policy. This configuration is not suitable for that network.
