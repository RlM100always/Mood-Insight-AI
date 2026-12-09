# PMData external research benchmark

Completed 9 December 2026. Source: Thambawita et al. (2020), PMData: A Sports Logging Dataset, https://doi.org/10.1145/3339825.3394926, CC BY-NC 4.0. Published for research and teaching. This is a non-Australian external benchmark, not an approved Australian cohort or clinical validation.

- [Successful run](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48224807985)
- [Original aggregate artifact](https://github.com/RlM100always/Mood-Insight-AI/actions/runs/48224807985/artifacts/16247481252)
- [Machine-readable results](PMDATA_EXTERNAL_RESULTS.json)
- [Pipeline](pmdata_external_benchmark.py)
- [Actual native model evaluation runner](pmdata_app_eval.mjs)

The official archive's selective access was unavailable; 48 required files were retrieved from the pinned published-data mirror recorded in the JSON. The input manifest hash is `72a6b8d6bda6ec8a653b738b921700bfac8d92208a7c5acabaef2a40fecd73c2`. No raw participant records or fitted weights have been committed.

## Results

16 people; 1,747 wellness reports; 1,728 valid unique mood days; 1,420 complete consecutive day pairs. The native module `mobile/src/ml/personal.ts` was executed in Node.js using actual published histories, not a native UI or live participant check-in. Twelve participants supplied evaluable histories, totalling 240 held-out pairs. Accuracy 75.83%, majority baseline 76.25%; MAE 0.250 versus 0.2375. Two histories passed the app gate, ten did not outperform the baseline, four had insufficient variation.

Pooled participant-separated models did not outperform previous-mood persistence on accuracy or macro F1. Chronological logistic regression obtained 74.91% accuracy, but macro F1 was 0.289 versus 0.351 for persistence. Class imbalance, small cohort, physical activity proxy and repeated measurements limit inference. No deployment of a PMData-trained model is authorized by this result.

To reproduce, run the published PMData external benchmark workflow. The approved Australian model training requirements and research ethics gates remain unchanged.
