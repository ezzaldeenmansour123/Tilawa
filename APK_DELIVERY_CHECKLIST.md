# Tilawa Pro / Tilawa PoC — APK delivery checklist

Use this list for every APK delivery (pro-build-N / poc-N). Do not deliver a link until every line is checked or explicitly marked not-run.

## Before delivery
- [ ] Downloaded the EXACT APK file CI published (the release asset, not a CI artifact zip).
- [ ] Recorded byte size and SHA-256 of the downloaded file.
- [ ] Compared the downloaded SHA-256 with the hash CI published for the release — STOP if they differ.
- [ ] Opened the APK (unzip -l) and listed embedded contents: databases, images, large files, assets/web/bundle.js — never trust a build-log summary.
- [ ] Checked the launcher icon bytes inside the APK against the user's supplied image — STOP if the icon was generated or replaced.
- [ ] Read package name, version and architecture from the artifact itself and recorded each value exactly.
- [ ] Checked the signing certificate fingerprint against the previous installable build — WARN the user before delivery if a new certificate forces uninstall + possible data loss.
- [ ] For every content claim (hadith counts, narrator counts, verified links, reciter lists): queried the embedded database for the counts — treat a claim as unproven when its data lives in a separate file, another database, or is absent from the artifact.
- [ ] Compared installed size implied by APK + required downloads with the size told to the user — correct the earlier figure when it differs.

## Delivery report (every delivery states)
- [ ] CI run number, commit SHA, APK size, SHA-256, signature type (debug/trial vs release).
- [ ] Verified facts separated from untested steps; the phone test that still has to happen named explicitly.
- [ ] No feature called complete from a clean UI, passing unit tests, or a successful CI log alone.
- [ ] Plain statement of anything not yet run (tap, download, offline check, device install).

## Standing facts (Tilawa)
- Stable debug keystore committed as tools/debug.keystore in both repos (CI-generated, public debug credentials) — from pro-build-26 / poc-16 onward, updates install over previous builds. A different certificate means uninstall first (export data first).
- Release tags use the workflow run number (pro-build-${run_number}, poc-${run_number}); failed runs consume numbers and produce no release. poc-19 does not exist.
- Pro: build-pro.yml runs on push to main AND workflow_dispatch. PoC: poc.yml is workflow_dispatch only (tier input, lite).
