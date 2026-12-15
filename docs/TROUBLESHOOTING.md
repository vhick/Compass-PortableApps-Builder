# Troubleshooting

| Error | Meaning / action |
|---|---|
| PRODUCTION_BLOCKED | Exact-build production acceptance missing; production requires a verified updater-disabled browser build. |
| PRIVATE_RC_REQUIRED / RC_PRUNE_BLOCKED | Legacy b1r4/b1r5 gate. Replace the entire kit with b1r7; public or private validation publishing and scoped pruning are supported. |
| Invalid prune Boolean | Use the workflow checkbox rather than an arbitrary string. |
| RELEASE_ALREADY_EXISTS | Existing release cannot be overwritten. Use publish=false to rebuild test artifacts. |
| Unsupported command-line flag warning | Chromium intentionally warns about host-resolver-rules. Dismiss the banner manually if desired; do not suppress security warnings. |
| NO_STABLE_WINDOWS_RELEASE | No suitable stable x64 mini-installer; do not fall back to prerelease or ARM64. |
| STABLE_VERSION_SCHEME_CHANGED | Upstream changed its date version scheme; review resolver and version mapping. |
| AMBIGUOUS_WINDOWS_ASSET | Multiple candidate assets; review new naming/architecture before adapting. |
| ASSET_DIGEST_MISSING / ASSET_INTEGRITY_FAILURE | Missing or mismatched trusted digest/size; do not bypass. |
| INSTALLER_LAYOUT_CHANGED / BROWSER_LAYOUT_AMBIGUOUS | Review archive listing and executable layout; do not run setup as workaround. |
| UPDATER_LAYOUT_CHANGED / UPDATER_SOURCE_CHANGED / UPDATER_FEED_CHANGED | New updater source shape requires audit. |
| SHARED_TAG_MOVED | A v1.1.1 tag no longer matches verified commit. Check repository; do not silently repin. |
| CS1504 / LAUNCHER_SOURCE_MISSING / LAUNCHER_PREFLIGHT_COMPILE_FAILED | Confirm the full kit is committed, including launcher/Launcher.cs. b1r2 resolves the native absolute source path and precompiles before acquisition. Read the compiler output; do not bypass the step. |
| Missing 7-Zip, Python or C# compiler | Runner environment changed. Review trusted runner tooling and provision reviewed version; don't install random SDKs. |
| Smoke timed out / profile initialization missing | Download logs. Headless mode may behave differently in this fork; don't disable sandbox or skip mandatory checks. |
| Known host browser directory changed | Review Procmon logs on test PC or VM. Do not harvest or delete host profile. |
| OFFICIAL_HELP_MISSING | Root help.html must exist; generated automatically unless customized. |
| INCOMPLETE_OUTPUT_SET | Inspect separate installer logs; validated ZIP/other installer retained when available. Use installer-only to retry. |
| Artifact unavailable | Full-build artifact expired (five days), run ID wrong, or no verified ZIP generated. Re-run full test or use valid release. |
| Existing untracked profile | Review migration and source ownership. No overwrite or reset. |
| Downgrade refused | Restore matching old full Data backup with old binaries into a separate copy. |
| Old offline-network warning | You are still launching b1r2. Extract a new b1r7 test package. |
| Update feed opens or unwanted installer starts | Close the browser and stop online testing. Report the exact build and behavior. Do not delete unrelated host files. |
| Normal sites fail on proxy-dependent network | This experimental launcher requests direct connections. Do not bypass your required proxy; use offline tests instead. |

The launcher uses WMI to avoid accidentally acting on unrelated browser processes. An inaccessible process with the same executable name may cause a conservative refusal. Close it voluntarily, not through forced termination. The launcher is unsigned; don't assume guaranteed antivirus compatibility. Never bypass Windows security controls. The upstream browser signature status must be verified separately on actual binaries. If any automated checks fail, retain workflow logs and the previously tested kit; no production baseline exists yet.

If your familiar profile appears empty after changing the optional workflow settings, check `chrome://version` and the variant suffix. Your old profile remains in its own Data tree. Reinstall the original configuration to use it. Never merge or convert profiles just to bypass mode isolation. A switch appearing in the command line or binary does not establish that Compass supports it.

### Process ownership errors
`PROCESS_OWNERSHIP_UNRESOLVED [before-launch]` or `[after-browser-exit]` means a candidate process could not be safely identified after retrying. On your PC close the identified browser normally, then try again. On GitHub Actions preserve the logs; do not disable the test or kill unrelated processes. `OWNERSHIP_TEST_FAILED` indicates the new Windows preflight failed; inspect its output. The b1r6 log did not identify the actual PID or phase, so it is not possible to prove the specific root cause of the missing WMI path from that run.
