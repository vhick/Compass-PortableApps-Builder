# Validation evidence through b1r12

## Confirmed b1r2 baseline
The supplied `logs_133858388006.zip` (run 49519366789, 2026-12-15) records 18 passing regression tests, both shared pins verified, successful C# preflight and launcher compilation, stable Compass 20261201.2033 / Chromium 159.0.8154.34 / commit dae362a192bc03134e8e710fb3c9b8f6d7f870b2, successful headless/relocation smoke, independent ZIP, validated custom NSIS PAF and complete requested output set. PAF SHA-256: 8b97bc3f78f5c9bc1d1f5bc74918913499ab5c828cded07605c8834c61510bd0. Artifact ID 16867643491. User reports offline GUI launch works. Neither official installer execution nor actual upgrade, online updater isolation, Platform identity, publication or complete host containment is established. Preserve b1r2 kit and artifact as rollback reference.

## b1r3 local evidence
23 Python regression tests passed; both workflow YAML files parsed; Python syntax and builder ZIP integrity checked. The five additional checks cover adapter gate removal, distinct smoke/online rules, feed-change rejection, production gate refusal, and mismatched launcher metadata. Static tests are not proof of browser networking. No C# compiler, Windows runner or browser was executed locally for b1r3. Headless smoke on the next Windows CI run still uses a wildcard diagnostic rule; online feed isolation remains manual/unverified. No actual PAF install, upgrades or publisher execution in this revision yet.

## b1r3 user-confirmed runtime evidence
The user confirmed normal online browsing with Ethernet enabled and supplied screenshots of the Chromium unsupported-flag banner and `ERR_NAME_NOT_RESOLVED` at the update-feed URL. These establish GUI launch and navigation-level mitigation, not updater isolation or full data containment. No b1r3 build log independently inspected in this revision.

## b1r4 local evidence
31 Python regression tests pass; both workflow YAML documents parse. Added fixture tests for private-only publication planning, visibility rejection, pruning refusal, complete output gating, production acceptance, shared publisher checksum formats, workflow output wiring, and retained warning behavior. These are local static/fixture tests, not actual GitHub publishing. No Windows C# compilation, browser run, installer installation or publisher invocation performed for b1r4 here.

## Remaining limits
The browser-only feed mapping and direct connections are experimental. No production publishing for updater-enabled binaries; no source-build fallback, no Chrome++ injection, no broad host harvesting, no encryption bypass. Cross-machine credentials may not roam. Actual Platform discovery/updater isolation, both installer engines' real upgrades, cross-drive testing, complete external-write audit, redistribution review and exact-build acceptance remain pending. No guarantee of byte-identical builds or compatibility with arbitrary future upstream changes.

## b1r5 local evidence
40 fixture/static tests pass, including all four flag combinations, unique build identities and release tags, typed Boolean parsing, separate profile state paths, diagnostic binary evidence, variant-specific private gate, ZIP metadata and smoke variant mismatch rejection, and no flag controls in installer-only. Both workflow YAML files parse. No actual b1r5 Windows execution, compiler, installer installation, profile upgrade or publisher run performed here. The original successful b1r2 Windows run and user-confirmed b1r3 online launch are the known working evidence; b1r4 publication was not confirmed by the user.

## b1r6 local evidence
The supplied b1r5 log `logs_133945750365.zip` records the preflight `PRIVATE_RC_REQUIRED` failure with engine both, publish and prune enabled; no packaging or publication took place in that run. The verified b1r5 ZIP is the base of b1r6. 42 local fixture/static tests pass, including visibility-independent planning without a repository API lookup, the exact failing flag/prune combination, all 24 candidate prefix combinations, legacy/production prefix isolation, and invalid Boolean rejection. Both workflow YAML documents parse; Python syntax and builder ZIP integrity are checked. No actual b1r6 Windows compilation, packaging, public publishing, pruning or installer upgrade has been executed here. The existing b1r2/b1r3 evidence remains the only verified Windows runtime baseline.

## b1r6 Windows failure and b1r7 local evidence
The supplied `logs_133951516127.zip` records 42 passing fixture tests, verified shared tags, successful extraction of Compass 20261201.2033 / Chromium 159.0.8154.34, and successful C# compilation with both optional flags enabled. Both flag literals were reported absent by the diagnostic scan. Actual smoke failed with an unresolved process image path; no ZIP, installer or release was generated. b1r7 adds read-only native process probing with query-only fallback, bounded retries, phase/PID diagnostics and a two-clear-scan shutdown check. 46 local Python fixture/static tests pass; the compiled Windows preflight test and actual browser smoke are pending on the next GitHub Actions run. No Windows compiler or runtime was executed locally for b1r7.

## b1r8 local validation
46 updated Python static/fixture tests pass, including all four configurations sharing Data/Profile, distinct release identities, no WMI scan or custom consent prompts, flag-change checkpoint ordering and unchanged workflow pins. Both workflow YAML files parse. The Windows preflight now also exercises the real launcher checkpoint routine with a file, nested empty folder, flag change, repeat launch, upgrade and downgrade rejection. That C# test and browser smoke are supplied but have not been executed here. Earlier b1r2 build and b1r3 user-confirmed online launch are the established Windows evidence; later revisions are not assumed working. Public release publishing, actual PAF upgrades, complete host containment and updater isolation remain unverified.

## b1r9 long-path update

The user reported a successful build followed by two launcher path-length errors. The b1r8 ZIP matched the supplied checksum. The old log contained no file path, browser version or stack trace. The upgrade copy and pre-launch scan are likely causes. No personal browser profile was provided or inspected.

Local checks cover 52 Python fixture and source checks, including a path that exceeds the old limit only during backup, source and release controls, smoke evidence, and installer-only ZIP rejection when the new smoke evidence is missing. The local test results are in local-test-results.txt.

Windows checks supplied for the next full build include the compiled ownership and checkpoint test, deep Unicode paths, nested empty directories, a locked file and retry, a moved browser folder and a populated long-path profile in the final launcher. These Windows checks have not been run in the authoring environment. A passing workflow still requires an interactive reopening of a copy of the affected profile to confirm the user's specific problem is resolved. Actual installer upgrades, updater isolation and public distribution remain unverified.

## b1r12 storage checks

The user confirmed that b1r9 works after selecting the right installer. The supplied b1r9 archive matched its saved checksum. All 52 baseline Python tests passed. The updated package has 62 passing local Python fixture and source checks, including scoped cache paths, retained storage types, rotation order, metadata requirements and installer-only rejection of incomplete evidence. The Windows C# tests and actual browser smoke tests are included in the full workflow. These tests were not run in this Linux environment. Check the Windows workflow result and a disposable desktop copy before using the update on your main installation.

No actual user profile was accessed. No files on the user's Windows drive were moved or removed. Space savings depend on the contents of each profile and the number of old checkpoints. Updater isolation, physical installer upgrades and PortableApps Platform behavior remain manual checks.
