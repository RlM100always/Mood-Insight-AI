# Mood Insight AI — CPS6001 thesis progress presentation

Updated 9 December 2026. Widescreen presentation and speech generation: [build 48286131991](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48286131991).

## Deliverables

- [Editable 18-slide PowerPoint](Mood_Insight_AI_Thesis_Progress_Presentation.pptx): 16:9 widescreen (13.333 × 7.5 inches), charcoal theme, Times New Roman, headings 34 pt, editable body text at least 24 pt; diagrams, actual data charts, technology logos, clickable navigation and fade transitions.
- [Matching presentation speech](Mood_Insight_AI_Presentation_Speech.docx).
- [Reproducible presentation generator](build_assets.py).
- [Evidence audit](THESIS_EVIDENCE_AUDIT.md): distinction between authentic screenshots, controlled QA outputs and research validation. The image hash table refers to the earlier audited version; the current deck additionally includes original controlled-QA screenshots from the same artifact.
- [Earlier rendered presentation and speech, slide images and layout report](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48232144812/artifacts/16249863419) (GitHub Actions artifact; retention applies).

## Research evidence

- [PMData external benchmark methodology](../research/PMDATA_EXTERNAL_BENCHMARK.md).
- [Aggregate model metrics and confusion matrices](../research/PMDATA_EXTERNAL_RESULTS.json).
- [Training and evaluation pipeline](../research/pmdata_external_benchmark.py) and [actual native model evaluation runner](../research/pmdata_app_eval.mjs).
- [Successful benchmark run](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48224807985).
- Real published observations: 16 participants, 1,728 unique valid mood days, 1,420 complete consecutive-day pairs. The exact personal-model module was evaluated offline on 240 held-out pairs from 12 evaluable participants: accuracy 75.83%, majority baseline 76.25%. The proposed 80% target was not achieved. PMData is an external non-Australian cohort, not clinical validation. Raw individual records and fitted weights are not committed.
- [ABS population statistics 2020–2022](https://www.abs.gov.au/statistics/health/mental-health/national-study-mental-health-and-wellbeing/2020-2022): background only, not individual-level training data.

## Application evidence

- [Android native functional test](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793) and [original screenshot artifact](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48133411793/artifacts/16200459289).
- [Android APK release downloads](https://github.com/RlM100always/Mood-Insight-AI/releases).
- Actual emulator screenshots show empty-state and controlled-QA outputs, explicitly distinguished from participant observations. Functional tests covered encrypted check-in persistence, journal editing, activity completion, backup export and restore, wrong-passphrase rejection and corrupted backup rejection.
- Android system navigation overlap was found in the screenshot audit. Full iOS functional acceptance, physical-device testing and independent security assessment remain open.

## Presentation use

In PowerPoint Slide Show mode, click the section buttons on slide 2 to jump to sections, and click the slide number to return to the overview. Data source, ML evidence and test log links open the relevant sources. The deck uses click-to-advance fade transitions. Google Slides may convert some effects.

Technology marks are from [Devicon v2.17.0](https://github.com/devicons/devicon). The SQLite mark denotes the database technology family, not a SQLCipher brand mark.

Cover details: Dihan Hossain Rudro; student number 2410356; supervisor Reza moasei (as supplied). Australian cohort approval, the planned participant study, explanation evaluation and full release acceptance remain incomplete. Do not describe the external benchmark as a validated Australian or production model.
