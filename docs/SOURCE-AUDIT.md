# Source audit — December 15, 2026

## Evidence and scope

Upstream repository: https://github.com/Compass-Browser/Compass
Stable release identified from GitHub's latest link: https://github.com/Compass-Browser/Compass/releases/tag/v20261201.2033. Newer observed v20261213.2001 and v20261213.1913 are prereleases. Windows support is described as beta in upstream README. Stable channel and Windows maturity are not synonymous. The resolver enumerates release pages and compares numeric date/time version components; it excludes prereleases, drafts and ARM64 assets, and fails on ambiguous or changed version schemes. x64 is the selected first target; ARM64 is out of scope.

Stable mini-installer asset: `CompassSetup-20261201.2033.exe` (GitHub lists roughly 135 MB), SHA-256 `969cc281a8c9318141a9d92826ae1cb75c5a2c14fedf88a3d9e240b61c3cc8ac`, published asset list: https://github.com/Compass-Browser/Compass/releases/expanded_assets/v20261201.2033. The GUI `CompassInstaller` is not used. The actual installer bytes and full source checkout were not available for execution in the authoring environment. No binary extraction or upstream Authenticode validation was performed here. The CI checks asset digest and size from authenticated GitHub API metadata, not the upstream Ed25519 feed or a verified publisher certificate. It records the exact upstream commit at runtime (no guessed SHA). Trust rests on the upstream GitHub release identity and checksum; a compromised upstream account remains a supply-chain risk.

| Location | Finding / implication | Evidence status |
|---|---|---|
| ARCHITECTURE.md | Chromium fork, C++ Views and TypeScript/Lit WebUI, profile-contained sidebar/spaces | upstream documentation inspected |
| config/chromium_version at stable tag | Chromium 159.0.8154.34 | exact stable file inspected |
| docs/building.md, tools/compass | GN/Ninja or Siso, depot_tools, Chromium DEPS, Python, Windows VS C++/MFC/ATL and pinned SDK; 150 GB minimum disk per docs | docs inspected; no full checkout |
| browser/sidebar/ | Sidebar persistence in profile JSON | architecture docs inspected |
| browser/updates/start_updater.cc | compile-time ENABLE_WIN_UPDATER conditional invokes StartWinUpdater | exact stable source inspected |
| browser/updates/win_updater.cc | timer-based feed download and execution of installer, no runtime disable found | exact stable source inspected |
| config/args/release.gn | compass_enable_win_updater = true | exact stable file inspected |
| browser/updates/BUILD.gn | win_updater source only compiled when flag enabled | main source inspected |
| docs/design/updates.md | conventional per-user install at %LOCALAPPDATA%\Compass; installed version monitored via registry; installer can leave new_compass.exe and version folder | docs inspected |
| Chromium user-data-dir documentation | supported Windows --user-data-dir redirection, normal cache below user data | Chromium docs inspected |
| mini-installer / Chromium installer archive | nested 7z resources, typically chrome.packed.7z / chrome.7z; versioned payload expected | Chromium source/docs inspected; actual Compass asset layout untested |
| compass.exe / chrome.exe | discovery restricted to x64 PE, adjacent descendant browser DLL and icudtl.dat | source docs + adapter; actual archive untested |
| child processes | Chromium browser/renderer/GPU/network/crash handling; same executable family or app directory processes | architecture inference; WMI scoped checks, runtime untested |
| registry, services, startup, shell, app-owned temp, OS integrations | conventional installer proven to affect host; other browser runtime traces not exhaustively audited | manual Process Monitor and registry comparison required |
| LICENSE | BSD-3-Clause, preserve actual upstream license and Chromium bundled notices | upstream repo inspected; full redistribution/trademark review pending |

URLs:
- https://github.com/Compass-Browser/Compass/blob/main/ARCHITECTURE.md
- https://github.com/Compass-Browser/Compass/blob/main/docs/building.md
- https://github.com/Compass-Browser/Compass/blob/main/docs/design/updates.md
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/browser/updates/win_updater.cc
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/browser/updates/start_updater.cc
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/config/args/release.gn
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/config/chromium_version
- https://github.com/chromium/chromium/blob/main/docs/user_data_dir.md
- https://chromium.googlesource.com/chromium/chromium/+/HEAD/chrome/tools/build/win/create_installer_archive.py
- https://security.googleblog.com/2024/07/improving-security-of-chrome-cookies-on.html
- https://github.com/Bush2021/chrome_plus — explicitly excluded: version.dll injection, primary target Google Chrome, GPL-3.0.

## Shared actions

Package Builder v1.1.1: `8bb85bdd4c9f6a75920d626b99a67d77539b509a`, verified via release link and action.yml. Inputs used: source-dir, output-dir, engine, running-exe, timeout-seconds, package-revision. Supported output fields installer-file, installer-sha256, custom-installer-file, custom-installer-sha256, official-installer-file, official-installer-sha256, app-id, app-version. The actual script emits installer JSON and sha256 sidecars; each engine is invoked separately for partial output retention. Official 3.9.26.0 source manifest and critical file hashes are checked by the central action. Custom engine may install NSIS with Chocolatey when missing. No bundled toolchain copy in this kit. Official generator accepts dot suffix and a restricted DisplayVersion charset; the date version and revision are space-separated without parentheses. Shared validators are evidence of syntactic compatibility only, not Platform acceptance.
- https://github.com/vhick/Portable-Package-Builder/releases/tag/v1.1.1
- https://github.com/vhick/Portable-Package-Builder/commit/8bb85bdd4c9f6a75920d626b99a67d77539b509a
- https://raw.githubusercontent.com/vhick/Portable-Package-Builder/v1.1.1/action.yml
- https://raw.githubusercontent.com/vhick/Portable-Package-Builder/8bb85bdd4c9f6a75920d626b99a67d77539b509a/scripts/build-official.ps1
- https://raw.githubusercontent.com/vhick/Portable-Package-Builder/8bb85bdd4c9f6a75920d626b99a67d77539b509a/scripts/generate-official-config.py

Publisher v1.1.1: `cb64f86ac2d8c67506db5832de07f9ff58cbeaeb`, verified via release and action.yml. Inputs used: files, tag, release-title, tag-prefix, keep-releases, prune, dry-run. It generates SHA256SUMS.txt, uses draft-then-verified-publication, and skips exact duplicate releases / rejects collisions. It publishes only ZIP and PAF assets, so build-record.json is embedded inside the ZIP, and separate installer provenance JSON remains in test artifacts/logs. Installer-only releases lack the ZIP record; keep the original full ZIP and build logs for provenance. Both tags rechecked against pins at workflow runtime. v1.1.0 packager and v1.0.1 publisher are previous released versions, not automatically adopted or locally validated for Compass.
- https://github.com/vhick/portable-release-publisher/releases/tag/v1.1.1
- https://github.com/vhick/portable-release-publisher/commit/cb64f86ac2d8c67506db5832de07f9ff58cbeaeb
- https://raw.githubusercontent.com/vhick/portable-release-publisher/v1.1.1/action.yml

PortableApps specification: https://portableapps.com/development/portableapps.com_format (indexed version 3.9, March 2, 2026). Updater matching by AppID: https://portableapps.com/node/57564. Direct current application directory and Platform source inspection were unavailable (robots restrictions / no matching indexed Compass package found). Official status **unverifiable**, not confirmed absent. Independent .vl identity is provisional until clean Platform tests; do not alter silently after production adoption. No global updater change.

## b1r3 update-feed audit (2026-12-15)

Exact stable source and current main still enable the custom installer updater. `browser/updates/update_manifest.h` defines `kUpdateServer` as `https://updates.compassbrowser.org`; `update_manifest.cc` forms channel manifest URLs from this constant; `win_updater.cc` uses the shared URL loader. b1r3 checks these source anchors before building and records hashes. Chromium's mapped host resolver recognizes `^NOTFOUND`. The browser-only targeted diagnostic rule plus direct connections is a mitigation, not proven isolation; production remains blocked. Sources:
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/browser/updates/update_manifest.h
- https://raw.githubusercontent.com/Compass-Browser/Compass/v20261201.2033/browser/updates/update_manifest.cc
- https://raw.githubusercontent.com/Compass-Browser/Compass/main/browser/updates/win_updater.cc
- https://raw.githubusercontent.com/chromium/chromium/main/net/dns/mapped_host_resolver.cc
- https://github.com/chromium/chromium/blob/main/net/docs/proxy.md

## b1r4 source recheck
- https://github.com/Compass-Browser/Compass/blob/dae362a192bc03134e8e710fb3c9b8f6d7f870b2/browser/updates/win_updater.cc — the exact known build still calls the shared URL loader and invokes the verified installer after download.
- https://chromium.googlesource.com/chromium/src/+/HEAD/chrome/browser/ui/startup/bad_flags_prompt.cc — host resolver flags are intentionally listed among security warning triggers.
- https://github.com/vhick/portable-release-publisher/blob/cb64f86ac2d8c67506db5832de07f9ff58cbeaeb/scripts/publish.py — configurable prefix, title, single-space checksum format, draft verification, no prerelease input. b1r4 accepts publisher checksum format and uses isolated `portable-rc-` prefix for private validation. No new shared versions adopted.

## Optional flags audit (b1r5)
Ungoogled Chromium documents `--disable-machine-id` and `--disable-encryption` (https://github.com/ungoogled-software/ungoogled-chromium/blob/master/docs/flags.md); Portapps documents `--disable-encryption-win` for its customized distributions (https://portapps.io/app/ungoogled-chromium-portable/). Compass support for the two exact requested switches is unverified; no claim that these flags work. b1r5 scans verified browser binaries for NUL-terminated switch literals (ASCII/UTF-16LE) and records a diagnostic result, never a proof of implementation or actual encryption behavior. Default is off, experimental profiles are isolated, and all experimental flag packages remain validation candidates. b1r6 supports either repository visibility.

## b1r6 publication policy audit
The pinned publisher implementation (https://raw.githubusercontent.com/vhick/portable-release-publisher/cb64f86ac2d8c67506db5832de07f9ff58cbeaeb/scripts/publish.py) accepts custom tag prefixes and scopes pruning to matching publisher-managed, published releases; immutable releases are not deleted. There is no prerelease input, so the validation label is in the release title and tag, not GitHub's prerelease field. Existing tags are intentionally outside new prefixes. GitHub confirms standard hosted runner usage is free for public repositories: https://docs.github.com/en/actions/concepts/billing-and-usage . Compass BSD 3-Clause license permits binary redistribution subject to notices and no endorsement; bundled third-party/installer terms still need review: https://github.com/Compass-Browser/Compass/blob/main/LICENSE .

## b1r7 process ownership adapter
The launcher uses Microsoft documented OpenProcess, QueryFullProcessImageNameW, WaitForSingleObject and GetExitCodeProcess with query/synchronization access only. See https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights and https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-queryfullprocessimagenamew . A missing WMI path alone no longer aborts a launch, but unresolved live candidates are not ignored. Windows probe and actual runtime tests remain required.

## b1r8 simplification
Previous revision notes above are historical. All flag choices now use the same Data/Profile. A verified checkpoint is made before known flag changes or upstream upgrades. The WMI-wide scan and custom consent popups are removed; the exclusive lock and known-path process checks remain, with bounded shutdown waiting. Unknown processes are not treated as proof of ownership. See PORTABILITY.md. PortableApps format documents Data as the persistent user-data folder: https://portableapps.com/development/portableapps.com_format . No change to shared action pins or updater findings.

## b1r9 Windows updater review

Reviewed 31 December 2026. The Windows release shown as stable was [v20261226.1200](https://github.com/Compass-Browser/Compass/releases/tag/v20261226.1200) with Chromium 159.0.8154.113. GitHub linked the tag to [9000ef2](https://github.com/Compass-Browser/Compass/commit/9000ef2dcaea728d77762fde1f04a696d37eda0e). The supplied launcher log contains no browser version. The builder still selects the newest compatible stable asset dynamically.

| Source | Finding |
| --- | --- |
| [Windows release settings](https://github.com/Compass-Browser/Compass/blob/v20261226.1200/config/args/release.gn) and [main](https://github.com/Compass-Browser/Compass/blob/main/config/args/release.gn) | Both set `compass_enable_win_updater = true`. This is a build setting. Setting it in the launcher cannot change an existing Windows binary. |
| [Browser startup patch](https://github.com/Compass-Browser/Compass/blob/v20261226.1200/patches/chrome-browser-chrome_browser_main.cc.patch) | PostBrowserStart calls StartUpdater on desktop. The Windows patch also calls RemoveProfileDesktopShortcuts. Check host shortcut behavior on a disposable test account before production use. |
| [Startup code](https://github.com/Compass-Browser/Compass/blob/v20261226.1200/browser/updates/start_updater.cc) and [main](https://github.com/Compass-Browser/Compass/blob/main/browser/updates/start_updater.cc) | Windows dispatch depends on ENABLE_WIN_UPDATER. No runtime off switch was found here. |
| [Windows updater](https://github.com/Compass-Browser/Compass/blob/v20261226.1200/browser/updates/win_updater.cc) and [main](https://github.com/Compass-Browser/Compass/blob/main/browser/updates/win_updater.cc) | The two retrieved copies matched. StartWinUpdater checks for duplicate startup and missing development-build version/key. The first check runs after two minutes, with a four-hour interval. A channel change or a manual check can also start the process. The command-line switches in RunInstaller apply to setup. |
| [Upstream update design](https://github.com/Compass-Browser/Compass/blob/main/docs/design/updates.md) | The Windows update channel accepts stable, beta or canary. Unknown values use stable. The documented automatic update toggle belongs to Android. The Windows installer targets the per-user installed copy. |

No supported Windows manual-only setting or launch switch was identified. The existing targeted resolver rule remains on ordinary launches of updater-enabled builds. It can trigger Chromium's warning and cannot guarantee updater isolation. A separate wildcard rule is for the headless smoke copy only. No security warnings are suppressed. The build records possible new switch and preference checks in `updater_review_lines` from the resolved tag's two updater files. This is a review hint with possible false positives and missed changes. It cannot turn off the restriction. Recheck the implementation, the exact binary and actual behavior before removing the rule.

## b1r9 path handling

The old launcher was compiled directly with the Framework compiler without an explicit target framework. Its tree scan and backup used ordinary paths throughout. Adding the old checkpoint folder and temporary suffix increases a typical full path by 59 characters. A local fixture demonstrates an ordinary 229-character file path turning into a 288-character destination. It models the failure mechanism. The two reported log entries do not reveal the precise path or step.

The new executable specifies .NET Framework 4.8 in its assembly target. Windows extended path syntax is confined to local file operations. The application and profile traversals check attributes before following directories. Backups include empty directories and retain SHA-256 verification. The old profile, ledger and incomplete copies stay in place if the file copy fails. No global long-path policy is changed. The short entry point, host filesystem, Explorer, NSIS and Chromium can still have independent restrictions.

- [Microsoft long-path support and per-app overrides](https://learn.microsoft.com/en-us/dotnet/framework/migration-guide/retargeting/4.6.x#long-path-support)
- [Microsoft path normalization](https://learn.microsoft.com/en-us/dotnet/framework/migration-guide/mitigation-path-normalization)
- [Windows extended drive and UNC paths](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation)

## b1r12 storage audit

The confirmed b1r9 source archive had SHA-256 `9b4eb3871cc8497e51b6e65c757f467e81776c31e5cdddc27f6652de138f5aa6`. In launcher/Launcher.cs, Checkpoint called CopyVerified on the entire profile. Walk copied all descendants. The --disk-cache-dir argument put PortableCache directly inside that tree. The launcher retained every completed and interrupted copy. The new rules in [PORTABILITY.md](PORTABILITY.md) reduce repeated writes while keeping the original browser storage layout.

Chromium identifies the [Windows user data and cache locations](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/user_data_dir.md), [GPU caches and their path scope](https://chromium.googlesource.com/chromium/src/gpu/+/a87b5b88ab025e6773ed4861574045d866319e78) and [generated code cache](https://chromium.googlesource.com/chromium/src/+/HEAD/content/browser/storage_partition_impl.cc). The exclusion policy is deliberately narrow. Web application data and storage partitions can contain irreplaceable content.

This revision starts from b1r9. It preserves the original missing-history and downgrade checks, flags, updater mitigation, packaging pins and publishing controls. Neither b1r10 nor b1r11 is an upgrade prerequisite.
