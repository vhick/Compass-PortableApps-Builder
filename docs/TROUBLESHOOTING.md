# Troubleshooting b1r8

- **Missing compiler source:** replace the entire kit, commit launcher/Launcher.cs; absolute-path compile preflight runs before download.
- **Unexpected profile path:** use the b1r8 launcher; all choices use Data/Profile. See PORTABILITY.md to copy the selected old profile and matching ledger safely.
- **Existing untracked profile / downgrade:** preserve the complete old folder and version ledger; follow migration/rollback instructions. Never delete markers to bypass the check.
- **Close Compass / launcher lock:** close Compass normally; check Task Manager for this copy. Do not kill unrelated processes. If the launcher crashed, ensure no orphan browser remains before updating. The b1r6 global process ownership error is no longer used.
- **Unsupported flag infobar:** Chromium intentionally warns about the targeted DNS rule. Dismiss it; no global security-warning suppression. The rule is not proven updater isolation.
- **Optional flags appear ineffective:** Compass support is unverified, including when they appear in chrome://version. Use secure defaults for normal tests and backup before changes.
- **PRIVATE_RC_REQUIRED:** old workflow files are still present; replace the entire kit. Public repositories work.
- **Feed/source change / asset digest missing / unknown version:** resolver refuses unreviewed upstream changes. Preserve the previous good release and inspect the changed layout rather than bypass checks.
- **Installer failure:** inspect the shared packager logs. Valid ZIP and successful installer outputs are retained as test artifacts; incomplete releases are not published.
- **Duplicate tag:** choose publish=false to repeat a test; do not overwrite an existing release. Review and increment revision for changed builder inputs. Pruning is optional and scoped.
- **Normal websites fail on a proxy-required network:** mitigation requests direct connections; don't circumvent your organization's proxy policy. This configuration is not suitable for that network.
