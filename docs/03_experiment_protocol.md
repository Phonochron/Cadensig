# Experiment protocol

## Configurations

[Experiment settings](../configs/experiments.yaml) define B0 (StandardScaler, dropout 0), E1 (RobustScaler, dropout 0), and E2 (StandardScaler, dropout 0.25). Each experiment changes one factor relative to B0. Keep the split, pair sampling, shared training settings, and evaluation procedure consistent across runs. Architecture and training fields marked `null` remain open.

## Split and leakage controls

- Sort the unique subject IDs and permute them with `numpy.random.default_rng(42)`. Allocate 35 subjects to training, the next 8 to validation, and the last 8 to testing. R2 verifies that every subject and observation key occurs in exactly one partition. The [split manifest](../configs/split_manifest.json) records the exact assignments and counts of 14,000, 3,200, and 3,200 rows.
- In R3, fit the selected scaler on training rows only. Apply the same fitted scaler to held-out enrollment references and verification probes, and save it with the corresponding model artifact. For training, restrict pairs to training subjects. Use validation data for checkpoint and threshold selection.
- For each held-out partition, use sessions 1–4 to build an enrollment reference per subject and sessions 5–8 as probes. A genuine trial claims its own subject's reference. An impostor trial claims a different subject's reference from the same partition. Fix trial construction and record counts before evaluation.
- R2 verifies that each validation and test subject has 200 enrollment observations and 200 verification observations, with chronological session boundaries and no shared rows between windows. All eight sessions are available for training subjects under the later training protocol.
- Treat genuine as the positive class and use scores where larger values indicate greater similarity. Select thresholds on validation data and freeze them before evaluating test data. Record the threshold policy and enrollment aggregation choice when they are defined.

## Prepared inputs

Each local `*_unscaled.npz` contains the original 31 timing features as a `float64` matrix in CSV column order. Subject, session, repetition, and the two extreme-timing flags are separate arrays. Rows retain their CSV order within each partition. The preparation manifest records the shape, feature order, and dataset SHA-256.

## Evaluation

| Metric | Interpretation |
| --- | --- |
| FAR | Fraction of impostor trials accepted at a given threshold |
| FRR | Fraction of genuine trials rejected at a given threshold |
| EER | Error rate at or near the ROC operating point where FAR and FRR meet |
| ROC-AUC | Area under the ROC curve, summarizing ranking of genuine versus impostor trials across thresholds |

Report FAR and FRR at the frozen validation threshold. Test EER and ROC-AUC summarize the test scores across thresholds. Analyze errors by verification session and subject using the frozen decision policy. Record the commit, data hash, split manifest, configuration, seed, run identifier, checkpoint path, and metric definitions.

This is the planned Cadensig methodology. The [CMU source study](https://www.cs.cmu.edu/~keystroke/) defines its own anomaly-detector evaluation.
