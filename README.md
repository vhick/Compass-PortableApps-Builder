# Compass PortableApps Builder — b1r5 OptionalPortabilityFlags (private validation candidate)

**Status: private validation candidate, not production-approved.** b1r2 passed Windows build, headless smoke and custom NSIS packaging. The user confirmed b1r3 launches online and its update-feed URL returns ERR_NAME_NOT_RESOLVED. This is browser navigation evidence, not proof of internal updater isolation. b1r4 retains the same mitigation and adds optional private validation release publishing. The Chromium unsupported-flag warning intentionally remains. No VM or adapter changes required. No prebuilt binaries in this kit.

## Quick start (GitHub Desktop)

1. Create a new local repository in GitHub Desktop, for example `Compass-PortableApps-Builder`. No fork or upstream clone is needed.
2. Extract this ZIP into that repository, with `.github`, `scripts`, `launcher`, `tests`, `docs`, `README.md` and `config.json` at the repository root (not another nested folder). Show hidden files if necessary.
3. Commit the files to `main` with a message such as `Add optional Chromium portability flags (b1r5)`. Click Publish repository. Keep it **private** for initial testing. Publishing a public repository does not confer redistribution rights; review the notices first.
4. On GitHub, select **Actions → Build Compass PortableApps → Run workflow**. Choose `custom-nsis` for the first build. Keep both experimental flags, `publish` and `prune` unchecked for the first run. The workflow downloads the latest suitable stable Windows x64 mini-installer, verifies its GitHub SHA-256, extracts the browser, compiles the launcher and runs an actual Windows headless smoke test. It then creates the ZIP and compiles your selected installer(s). A failed mandatory check stops the relevant work.
5. Open the completed run. Under Artifacts, download `compass-portableapps` (retention five days). Inspect `output-set.json`, `build-record.json`, the installer provenance JSON files and SHA-256 files. Even a complete output set may be experimental-test-only. A failed installer does not invalidate the independently checked ZIP; incomplete sets are not publishable.
6. For integration testing, repeat using `both`, or reuse the first ZIP via the installer-only workflow. See below. Do not use a real profile or sign into accounts in this candidate.
7. Extract into a new disposable test folder on your PC; leave Ethernet or Wi-Fi enabled. Back up any existing Compass data and avoid testing alongside an installed Compass copy. Launch `CompassPortable.exe` (not the internal EXE). Read and accept the experimental warning once per upstream version; a valid b1r3 acknowledgement is reused. Do not use this build with real credentials or on a network requiring a proxy. An installer could still execute if the mitigation fails.
8. Open `chrome://version` to check the Profile Path and command line. Visit a normal website without signing in; then try `https://updates.compassbrowser.org/stable.json` (expect a DNS failure). If the feed opens, stop testing and report it. Check for unwanted host writes or an installed Compass copy, and do not delete unrelated data. See `docs/ACCEPTANCE.md` for the short test sequence and remaining release gates.

## Workflow settings

| Input | Default | Meaning |
|---|---|---|
| installer_engine | custom-nsis | custom-nsis, official, both; ZIP produced independently |
| disable_machine_id | false | experimental pass-through; support unverified |
| disable_encryption_win | false | experimental pass-through; may weaken credential protection |
| publish | false | private validation release for updater-enabled binaries; public production requires updater-disabled source and exact acceptance |
| prune | false | production only; rejected for private validation releases |

No native build mode, no installer toolchain duplication, no fork, no PAT, no scheduled CI. The fixed mode is PORTABLEAPPS. `windows-2022` is the selected standard runner, with Python 3.11+, 7-Zip, .NET Framework C# compiler and GH CLI detected; missing tools produce an actionable failure. The two shared actions are pinned to the exact published v1.1.1 commits. The official compiler is supplied centrally by the packager, not this repository. The shared custom engine may install NSIS through Chocolatey if absent; its exact dependency version is not pinned by the shared action.

### Installer-only rebuild

Choose **Actions → Installer-only rebuild → Run workflow**. Choose `actions-run` and enter the numeric run ID from `https://github.com/OWNER/REPO/actions/runs/123456789` (not the artifact ID); or choose `release-tag` and enter a previously published complete PortableApps release tag. The workflow only accepts a completed same-repository full build artifact or a publisher-managed release with checksums. The previous ZIP, its manifest and upstream asset/tag identity are verified before use. Only fresh selected PAF installers and evidence are emitted. The original ZIP is held in scratch. This revision deliberately rejects a different builder revision. The original flag configuration is inherited from the verified ZIP, never changed during installer-only rebuilds. Private validation publication is available for same-revision verified ZIPs with `publish=true`, `prune=false`, in private repositories only. The installer-only release tag, if eligible, ends in `-installer-only` to avoid collisions with a complete release.

## Files, identity and updates

`CompassPortable.vl` is the selected independent package identity; do not silently rename it. The shared packaging source accepts the period, but Platform and real installation acceptance remain pending. Each flag selection uses a distinct filename and release tag (m0e0, m1e0, m0e1, m1e1); AppID is unchanged. The upstream date-based version is retained in DisplayVersion; numeric PackageVersion uses `YYYY.MMDD.HHMM.revision`, so `20261201.2033` maps to `2026.1201.2033.5`. The AppID is independent of both. Installers and ZIPs have distinct filenames. No package is claimed to be an officially listed PortableApps release.

See [Portability design](docs/PORTABILITY.md), [Source audit](docs/SOURCE-AUDIT.md), [Acceptance tests](docs/ACCEPTANCE.md), [Troubleshooting](docs/TROUBLESHOOTING.md), [Validation evidence](docs/VALIDATION.md). Review upstream releases regularly; rebuild when security updates arrive and stop using outdated candidates. Application security updates for production must come from reviewed independent builds once a safe updater-disabled upstream distribution exists. Use a disposable profile for limited online validation only, not daily browsing.

## b1r2: launcher compiler correction and launch flags

The b1r1 Windows run (uploaded logs_133854188685.zip) passed 15 fixture tests, resolved Compass 20261201.2033 / Chromium 159.0.8154.34 and staged the browser. It failed at C# compilation with CS1504 because the compiler resolved the relative source argument to the repository root. b1r2 resolves the source via PowerShell ProviderPath, uses a native absolute path, splats individual compiler arguments, and runs an actual source-only compile preflight before downloading the browser. The final launcher is still compiled with its upstream icon.

The launcher retains `--no-default-browser-check` and adds `--disable-breakpad` (Chromium crash-reporting switch; actual Windows Crashpad behavior remains to be verified). `--disable-machine-id` and `--disable-encryption-win` were not verified Compass switches and were intentionally omitted in b1r2–b1r4; no encryption bypass or Chrome++ DLL injection is included. The browser retains its existing security model. Inspect `chrome://version` in your test copy to verify the command line; presence alone does not prove a switch is effective. The b1r2 offline restriction is replaced in b1r3 by a targeted diagnostic rule; the production gate remains unchanged.

## b1r3: simplified online test

The updater-enabled build is now labeled `online-test` in its record. The launcher removes adapter detection, shows a one-time warning per version, and maps only `updates.compassbrowser.org` to `^NOTFOUND` using the Chromium host resolver. `--no-proxy-server` requests direct connections; proxy-dependent networks are unsupported in this test mode. Automated headless smoke still uses the wildcard diagnostic rule, not the interactive network rule. The resolver rejects changes to the audited feed host/source layout. No Windows-wide changes or injection. No guarantee that every updater request obeys the mapping; no production eligibility granted.

## b1r4: publish a private validation candidate

After the first b1r4 test build, use a disposable test profile to check restart persistence and installation/reinstallation. To publish, review redistribution rights first and keep the repository private. Run **Build Compass PortableApps** again with `publish=true`, `prune=false` and your chosen engine. The build verifies private visibility before downloading and again before the publisher runs, requires a complete validated output set, checks the tag is unused, and runs the pinned publisher in dry-run then live mode. For example: `portable-rc-v20261201.2033-b1r4-portableapps-custom-nsis`. The title begins `PRIVATE VALIDATION ONLY`. This is a standard private GitHub release with a clear candidate label, not a GitHub prerelease flag (the shared publisher has no such input). Do not change visibility of a repository containing these candidate packages. No public production release is authorized for the updater-enabled binaries.

No force-rebuild input is needed: `publish=false` always starts a fresh test build; `publish=true` refuses existing tags, never overwrites. Installer-only accepts a same-revision full-build private candidate tag, or its same-repository Actions run, and preserves the original build identity. Shared publisher single-space SHA256SUMS lines and local double-space lines are both supported. Candidate pruning is prohibited. Keep build logs for standalone installer provenance.

Chromium intentionally warns about host resolver flags. Do not suppress the warning or change Windows policies. The candidate still uses direct connections only and a disposable test profile. No production eligibility is inferred from a DNS error. See docs/ACCEPTANCE.md for manual checks.

## b1r5: optional portability flags

Two independent unchecked workflow settings pass `--disable-machine-id` and `--disable-encryption-win` respectively. These switches are documented for other forks, not verified for Compass. The builder scans the verified browser EXE/DLL files for switch literals and records evidence; this is a diagnostic hint only, not a source audit or proof of behavior. Selected flags are passed even when evidence is absent, because this is explicitly a disposable experiment. No source patches, DLL injection, credential conversion or decryption are performed.

The default configuration `m0e0` keeps `Data/Profile`, `Data/Versions`, `Data/Checkpoints`, and `Data/Runtime` unchanged. Every experimental combination uses a separate `Data/ExperimentalProfiles/<variant>/` tree with its own Profile, Versions, Checkpoints and Runtime. A build with a different choice never opens the default or another variant's profile. On first launch, experimental mode asks for acknowledgement; do not sign in or store credentials. Keep the same options for upgrades, and back up the entire Data tree. No automatic copying or conversion between modes. Changing a variant may show an empty browser profile; your original profile is still in Data. Earlier launchers only understand their original metadata; use matching binaries and backups.

| Selection | Variant | Profile |
|---|---|---|
| Neither | m0e0 | Data/Profile |
| Machine ID only | m1e0 | Data/ExperimentalProfiles/m1e0/Profile |
| Encryption only | m0e1 | Data/ExperimentalProfiles/m0e1/Profile |
| Both | m1e1 | Data/ExperimentalProfiles/m1e1/Profile |

Example full release tag: `portable-rc-v20261201.2033-b1r5-m1e1-portableapps-custom-nsis`. The same configuration ID is included in ZIP and PAF filenames and build fingerprint; installer-only releases preserve it. Do not install different variants into the same physical destination unless intentionally switching configurations; the AppID is shared so the Platform does not treat them as different products. Use separate parent directories for parallel test installs. Experimental variants remain private-validation-only even if a future source release disables its updater. No public production publishing or pruning for these candidates.

References: https://github.com/ungoogled-software/ungoogled-chromium/blob/master/docs/flags.md ; https://portapps.io/app/ungoogled-chromium-portable/ ; https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow .
