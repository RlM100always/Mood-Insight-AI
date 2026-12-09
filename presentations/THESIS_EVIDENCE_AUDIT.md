# Thesis evidence audit — 9 December 2026

Scope: rendered 18-slide presentation at Git blob b8ebbf0c6e96906fb2e9dfaacaf82983a1b1838b; original Android evidence run 48133411793 (head 21f52208), job 147720869755, artifact 16200459289. The local PPTX Git-blob hash matched the repository. The following screenshot hashes were calculated from both the embedded PPTX image bytes and the original downloaded artifact; all six distinct images matched (Today appears twice).

| Asset | SHA-256 | What it shows |
|---|---|---|
| android-today.png | b36200600b0b52918fc9c88ac280f0a01f67ac4473ea58c4a53a0a0328c09b07 | Empty dashboard; not the save confirmation |
| android-activities.png | e92dfa403f77d4f0c89df5a0b48d4f9b19c82839e382355560a60d14829a081d | Activity selection interface |
| android-journal.png | 263c327cd7f76019b1c09ae6d40dd4dfe5f34d64631668c9b5be191b7ae00cf6 | Journal filters, before QA entries |
| android-patterns.png | f9188c9c59238c825d1af62c57cff4d9de5ce38cde1dddbef13f9d4c706efc68 | Model abstention, insufficient history |
| android-progress.png | 64fcf03595ce1235979e61e017cc393efa2c1603e87bad6ed27b5a704428d128 | Empty weekly progress |
| android-privacy.png | cd67c85649b8832aec94398460ef8fb19c254f27522d6ca312ed3752f89b124f | Privacy and diagnostics controls; not a visible diagnostic PASS |

All six source PNGs are 1080 × 1920. The 160 × 160 technology logos are not application output. The screenshot review revealed an Android system navigation bar overlapping the app tabs, which must be fixed and retested; the screenshots are authentic but this is a visual acceptance defect. No screenshot has been altered to conceal it.

## Functional output vs presentation

The same run's logs explicitly reported successful install, consent and SQLCipher initialization, save and confirmation, editable journal, persistence across full app restart, guided activity completion, feedback tap, progress rendering, native local-storage diagnostic, encrypted backup creation/restore, wrong-passphrase rejection and corrupted-backup rejection. The feedback assertion checks interaction, not a persisted rating value. Additional screenshots from the disposable QA device show one controlled mood record, a recommendation, one weekly check-in and backup restore. These are real app outputs from synthetic QA inputs; they are never participant observations or research accuracy evidence. The privacy QA screenshot does not visibly show PASS, so only the log supports that assertion. Successful Android run 48223435996 is another emulator run; neither run establishes physical-device or iOS acceptance.

Source: https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793
Artifact: https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793/artifacts/16200459289

## Research audit

PMData external benchmark run 48224807985 completed successfully, and the aggregate report is retained at research/PMDATA_EXTERNAL_RESULTS.json. 16 people, 1,728 unique valid days, 1,420 complete consecutive pairs; app algorithm evaluated offline on 12 people's 240 held-out pairs. Accuracy 182/240 = 75.83%; majority baseline 183/240 = 76.25%; MAE 0.250 vs 0.2375. Two histories passed the personal gate, ten did not, four had insufficient variation. This is not a native prediction screenshot, production model, Australian validation or proof of recommendation effectiveness. Unseen-person accuracy was best for the previous-mood baseline (68.80%); fixed-parameter chronological logistic regression achieved 74.91% accuracy but lower macro F1 (0.289) than previous mood (0.351). Original proposal target >=80% on real-only test data was not met. The proposed 5-fold grid search, inference-time evaluation, explanation clarity >=4/5, preference >=70%, and 30+ participant study remain unverified. The external benchmark is exploratory rather than a completed thesis evaluation. Label distribution is imbalanced and movement is Fitbit moderate/vigorous minutes, not self-reported exercise.

Source provenance: the original paper (DOI 10.1145/3339825.3394926) described CC BY-NC 4.0, while the current Simula dataset page https://datasets.simula.no/pmdata/ states CC BY 4.0. Record this discrepancy and retain conservative research-only use pending confirmation of reuse terms for the downloaded pinned mirror; no raw records or derived model weights are deployed. Data were retrieved from a pinned mirror after official selective archive access failed; original archive equivalence has not been verified by independent file checksums. The Australian Bureau of Statistics 42.9%, 21.5%, 17.2% figures match the official source https://www.abs.gov.au/statistics/health/mental-health/national-study-mental-health-and-wellbeing/2020-2022 and are population context only.

## Open acceptance items

- Android tab bar safe-area defect and updated native capture with visible assertions.
- Full iOS functional testing: run 48223441617 failed during simulator boot/launch; earlier screenshot-only successes do not establish functionality.
- Current dependency candidate achieved a clean npm audit in isolation; confirm final committed dependencies and release checks separately.
- Australian cohort approval/consent, representative participant-level research, independent security assessment and physical-device testing.
- Missing student, registration and supervisor details.

Audit distinguishes source authenticity, functional behavior and research validity; none substitutes for the others.
