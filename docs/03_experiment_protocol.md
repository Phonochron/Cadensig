# Experiment protocol

## Configurations

[Experiment settings](../configs/experiments.yaml) define B0 (StandardScaler, dropout 0), E1 (RobustScaler, dropout 0), and E2 (StandardScaler, dropout 0.25). Each experiment changes one factor relative to B0. Keep the split, pair sampling, shared training settings, and evaluation procedure consistent across runs. Architecture and training fields marked `null` remain open.

## Split and leakage controls

- Split by subject before fitting preprocessing or constructing training pairs. Use seed 42 with target counts of 35 training, 8 validation, and 8 test subjects. Verify that each subject belongs to exactly one partition. Assignments are pending R2 in the [split manifest](../configs/split_manifest.json).
- Fit each scaler on training rows and transform validation and test rows with that fitted scaler. Restrict training pairs to training subjects. Use validation data for checkpoint and threshold selection.
- For each held-out partition, use sessions 1–4 to build an enrollment reference per subject and sessions 5–8 as probes. A genuine trial claims its own subject's reference. An impostor trial claims a different subject's reference from the same partition. Fix trial construction and record counts before evaluation.
- Treat genuine as the positive class and use scores where larger values indicate greater similarity. Select thresholds on validation data and freeze them before evaluating test data. Record the threshold policy and enrollment aggregation choice when they are defined.

## Evaluation

| Metric | Interpretation |
| --- | --- |
| FAR | Fraction of impostor trials accepted at a given threshold |
| FRR | Fraction of genuine trials rejected at a given threshold |
| EER | Error rate at or near the ROC operating point where FAR and FRR meet |
| ROC-AUC | Area under the ROC curve, summarizing ranking of genuine versus impostor trials across thresholds |

Report FAR and FRR at the frozen validation threshold. Test EER and ROC-AUC summarize the test scores across thresholds. Analyze errors by verification session and subject using the frozen decision policy. Record the commit, data hash, split manifest, configuration, seed, run identifier, checkpoint path, and metric definitions.

This is the planned Cadensig methodology. The [CMU source study](https://www.cs.cmu.edu/~keystroke/) defines its own anomaly-detector evaluation.
