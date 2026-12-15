# Compass PortableApps Builder — b1r3 SimplifiedPortability

**Status: experimental online validation candidate.** b1r2 passed Windows build, headless smoke, custom NSIS packaging and user-confirmed offline launch. b1r3 removes the network-adapter requirement. It uses a browser-only DNS rule targeting the audited Compass update feed and direct connections; this is not verified updater isolation. No VM required for basic tests. Production publishing is still blocked for updater-enabled binaries. No prebuilt browser or launcher is included in the builder ZIP.

## Quick start (GitHub Desktop)

1. Create a new local repository in GitHub Desktop, for example `Compass-PortableApps-Builder`. No fork or upstream clone is needed.
2. Extract this ZIP into that repository, with `.github`, `scripts`, `launcher`, `tests`, `docs`, `README.md` and `config.json` at the repository root (not another nested folder). Show hidden files if necessary.
3. Commit the files to `main` with a message such as `Simplify Compass portable launcher (b1r3)`. Click Publish repository. Keep it **private** for initial testing. Publishing a public repository does not confer redistribution rights; review the notices first.
4. On GitHub, select **Actions → Build Compass PortableApps → Run workflow**. Choose `custom-nsis` for the first build. Keep `publish` and `prune` unchecked. The workflow downloads the latest suitable stable Windows x64 mini-installer, verifies its GitHub SHA-256, extracts the browser, compiles the launcher and runs an actual Windows headless smoke test. It then creates the ZIP and compiles your selected installer(s). A failed mandatory check stops the relevant work.
5. Open the completed run. Under Artifacts, download `compass-portableapps` (retention five days). Inspect `output-set.json`, `build-record.json`, the installer provenance JSON files and SHA-256 files. Even a complete output set may be experimental-test-only. A failed installer does not invalidate the independently checked ZIP; incomplete sets are not publishable.
6. For integration testing, repeat using `both`, or reuse the first ZIP via the installer-only workflow. See below. Do not use a real profile or sign into accounts in this candidate.
7. Extract into a new disposable test folder on your PC; leave Ethernet or Wi-Fi enabled. Back up any existing Compass data and avoid testing alongside an installed Compass copy. Launch `CompassPortable.exe` (not the internal EXE). Read and accept the experimental warning once per upstream version and builder revision. Do not use this build with real credentials or on a network requiring a proxy. An installer could still execute if the mitigation fails.
8. Open `chrome://version` to check the Profile Path and command line. Visit a normal website without signing in; then try `https://updates.compassbrowser.org/stable.json` (expect a DNS failure). If the feed opens, stop testing and report it. Check for unwanted host writes or an installed Compass copy, and do not delete unrelated data. See `docs/ACCEPTANCE.md` for the short test sequence and remaining release gates.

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

`CompassPortable.vl` is the selected independent package identity; do not silently rename it. The shared packaging source accepts the period, but Platform and real installation acceptance remain pending. The upstream date-based version is retained in DisplayVersion; numeric PackageVersion uses `YYYY.MMDD.HHMM.revision`, so `20261201.2033` maps to `2026.1201.2033.3`. The AppID is independent of both. Installers and ZIPs have distinct filenames. No package is claimed to be an officially listed PortableApps release.

See [Portability design](docs/PORTABILITY.md), [Source audit](docs/SOURCE-AUDIT.md), [Acceptance tests](docs/ACCEPTANCE.md), [Troubleshooting](docs/TROUBLESHOOTING.md), [Validation evidence](docs/VALIDATION.md). Application security updates must come from reviewed independent builds once a safe updater-disabled upstream distribution exists. Use a disposable profile for limited online validation only, not daily browsing.

## b1r2: launcher compiler correction and launch flags

The b1r1 Windows run (uploaded logs_133854188685.zip) passed 15 fixture tests, resolved Compass 20261201.2033 / Chromium 159.0.8154.34 and staged the browser. It failed at C# compilation with CS1504 because the compiler resolved the relative source argument to the repository root. b1r2 resolves the source via PowerShell ProviderPath, uses a native absolute path, splats individual compiler arguments, and runs an actual source-only compile preflight before downloading the browser. The final launcher is still compiled with its upstream icon.

The launcher retains `--no-default-browser-check` and adds `--disable-breakpad` (Chromium crash-reporting switch; actual Windows Crashpad behavior remains to be verified). `--disable-machine-id` and `--disable-encryption-win` are not verified Compass switches and are intentionally omitted; no encryption bypass or Chrome++ DLL injection is included. The browser retains its existing security model. Inspect `chrome://version` in your test copy to verify the command line; presence alone does not prove a switch is effective. The b1r2 offline restriction is replaced in b1r3 by a targeted diagnostic rule; the production gate remains unchanged.

## b1r3: simplified online test

The updater-enabled build is now labeled `online-test` in its record. The launcher removes adapter detection, shows a one-time warning per version, and maps only `updates.compassbrowser.org` to `^NOTFOUND` using the Chromium host resolver. `--no-proxy-server` requests direct connections; proxy-dependent networks are unsupported in this test mode. Automated headless smoke still uses the wildcard diagnostic rule, not the interactive network rule. The resolver rejects changes to the audited feed host/source layout. No Windows-wide changes or injection. No guarantee that every updater request obeys the mapping; no production eligibility granted.
