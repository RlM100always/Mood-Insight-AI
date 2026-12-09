# Mood Insight AI — CPS6001 thesis progress presentation

## Deliverables

- `Mood_Insight_AI_Thesis_Progress_Presentation.pptx` — 18 editable slides, 4:3, white canvas, coloured title bands, Times New Roman.
- `Mood_Insight_AI_Presentation_Speech.docx` — matching slide-by-slide speaker script.

## Verified evidence (8 December 2026)

- [Android APK build and emulator E2E](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793): passed, commit 21f52208. APK signature verification, consent, encrypted check-in persistence, journal editing, guided activity, feedback control, progress and storage diagnostics passed. Encrypted backup export, correct-password restore, same-day conflict preservation, wrong-password rejection and corrupted-ciphertext rejection also passed.
- [React Native checks](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411938): passed.
- [CodeQL](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133412087): passed. This is not a certification of security.
- [Android screenshot artifact](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793/artifacts/16200459289): the presentation uses only the six named non-QA screenshots captured before test check-in entry. No generated mood history, simulated model scores or participant records appear in the presentation.
- [iOS build and launch](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133268316): passed at commit 52eeaa84. The [subsequent run](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411824) did not complete successfully; iOS functional acceptance remains unverified.
- [ABS National Study of Mental Health and Wellbeing 2020–2022](https://www.abs.gov.au/statistics/health/mental-health/national-study-mental-health-and-wellbeing/2020-2022): real population-level statistics used for background, not training or evaluation.

## Remaining research and release requirements

No approved individual-level Australian longitudinal mood dataset is available in the repository. No real-participant prediction performance, clinical outcome or user-study result is claimed. Approved data access, ethics and secondary-use permission are required before running the guarded research pipeline. Internal QA uses controlled software-test inputs only, not human research data. Full iOS functional checks, physical-device testing, independent security review and verified dependency remediation remain open.

The generator `build_assets.py` uses the recorded Android artifact and regenerates both deliverables. The student name, registration number and supervisor details must be supplied before submission.
