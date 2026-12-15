# Compass PortableApps Builder — b1r2 (offline validation candidate)

**Status: source-audited / locally fixture-tested / Windows execution not yet verified. Do not use as your daily browser.** This kit builds only PortableApps output. The current upstream stable Windows mini-installer contains an updater that installs a conventional copy on the host. There is no verified runtime disable switch. The kit deliberately refuses production publishing for updater-enabled builds. Its test launcher requires an offline VM for interactive use. No actual browser, installer or launcher EXE is prebuilt in this ZIP.

## Quick start (GitHub Desktop)

1. Create a new local repository in GitHub Desktop, for example `Compass-PortableApps-Builder`. No fork or upstream clone is needed.
2. Extract this ZIP into that repository, with `.github`, `scripts`, `launcher`, `tests`, `docs`, `README.md` and `config.json` at the repository root (not another nested folder). Show hidden files if necessary.
3. Commit the files to `main` with a message such as `Initial Compass builder b1r2`. Click Publish repository. Keep it **private** for initial testing. Publishing a public repository does not confer redistribution rights; review the notices first.
4. On GitHub, select **Actions → Build Compass PortableApps → Run workflow**. Choose `custom-nsis` for the first build. Keep `publish` and `prune` unchecked. The workflow downloads the latest suitable stable Windows x64 mini-installer, verifies its GitHub SHA-256, extracts the browser, compiles the launcher and runs an actual Windows headless smoke test. It then creates the ZIP and compiles your selected installer(s). A failed mandatory check stops the relevant work.
5. Open the completed run. Under Artifacts, download `compass-portableapps` (retention five days). Inspect `output-set.json`, `build-record.json`, the installer provenance JSON files and SHA-256 files. Even a complete output set may be offline-test-only. A failed installer does not invalidate the independently checked ZIP; incomplete sets are not publishable.
6. For integration testing, repeat using `both`, or reuse the first ZIP via the installer-only workflow. See below. Do not use a real profile or sign into accounts in this candidate.
7. Extract into a disposable Windows VM, disconnect all VM network adapters, and launch `CompassPortable.exe`. Alternatively install the test PAF into a fresh PortableApps Platform directory in that VM. The launcher warns and refuses interactive launch if Windows reports an active network. Never start the internal `App/Compass` executable directly. The DNS diagnostic guard is not an isolation sandbox; keep the VM disconnected throughout testing.
8. Open `chrome://version` to check Profile Path. It must end in `Data\Profile\Default` or another selected profile within `Data\Profile`. Test local pages, spaces, sidebar, pinning, bookmarks and relaunch. See `docs/ACCEPTANCE.md` before any real use.

## Workflow settings

| Input | Default | Meaning |
|---|---|---|
| installer_engine | custom-nsis | custom-nsis, official, both; ZIP produced independently |
| publish | false | production only; fails closed on current Compass upstream |
| prune | false | opt-in pruning of publisher-owned mutable releases; keep 3 |

No native build mode, no installer toolchain duplication, no fork, no PAT, no scheduled CI. The fixed mode is PORTABLEAPPS. `windows-2022` is the selected standard runner, with Python 3.11+, 7-Zip, .NET Framework C# compiler and GH CLI detected; missing tools produce an actionable failure. The two shared actions are pinned to the exact published v1.1.1 commits. The official compiler is supplied centrally by the packager, not this repository. The shared custom engine may install NSIS through Chocolatey if absent; its exact dependency version is not pinned by the shared action.

### Installer-only rebuild

Choose **Actions → Installer-only rebuild → Run workflow**. Choose `actions-run` and enter the numeric run ID from `https://github.com/OWNER/REPO/actions/runs/123456789` (not the artifact ID); or choose `release-tag` and enter a previously published complete PortableApps release tag. The workflow only accepts a completed same-repository full build artifact or a publisher-managed release with checksums. The previous ZIP, its manifest and upstream asset/tag identity are verified before use. Only fresh selected PAF installers and evidence are emitted. The original ZIP is held in scratch. This revision deliberately rejects a different builder revision. Keep `publish` off for the current upstream. The installer-only release tag, if eligible, ends in `-installer-only` to avoid collisions with a complete release.

## Files, identity and updates

`CompassPortable.vl` is the selected independent package identity; do not silently rename it. The shared packaging source accepts the period, but Platform and real installation acceptance remain pending. The upstream date-based version is retained in DisplayVersion; numeric PackageVersion uses `YYYY.MMDD.HHMM.revision`, so `20261201.2033` maps to `2026.1201.2033.2`. The AppID is independent of both. Installers and ZIPs have distinct filenames. No package is claimed to be an officially listed PortableApps release.

See [Portability design](docs/PORTABILITY.md), [Source audit](docs/SOURCE-AUDIT.md), [Acceptance tests](docs/ACCEPTANCE.md), [Troubleshooting](docs/TROUBLESHOOTING.md), [Validation evidence](docs/VALIDATION.md). Application security updates must come from reviewed independent builds once a safe updater-disabled upstream distribution exists. Do not allow this test candidate to browse the public web.

## b1r2: launcher compiler correction and launch flags

The b1r1 Windows run (uploaded logs_133854188685.zip) passed 15 fixture tests, resolved Compass 20261201.2033 / Chromium 159.0.8154.34 and staged the browser. It failed at C# compilation with CS1504 because the compiler resolved the relative source argument to the repository root. b1r2 resolves the source via PowerShell ProviderPath, uses a native absolute path, splats individual compiler arguments, and runs an actual source-only compile preflight before downloading the browser. The final launcher is still compiled with its upstream icon.

The launcher retains `--no-default-browser-check` and adds `--disable-breakpad` (Chromium crash-reporting switch; actual Windows Crashpad behavior remains to be verified). `--disable-machine-id` and `--disable-encryption-win` are not verified Compass switches and are intentionally omitted; no encryption bypass or Chrome++ DLL injection is included. The browser retains its existing security model. Inspect `chrome://version` in the isolated test VM to verify the command line; presence alone does not prove a switch is effective. The automatic updater remains unresolved; offline test-only restrictions and production gate are unchanged.
