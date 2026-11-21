# Experiment protocol

## Configurations

[Experiment settings](../configs/experiments.yaml) define B0 (StandardScaler, dropout 0), E1 (RobustScaler, dropout 0), and E2 (StandardScaler, dropout 0.25). Each experiment changes one factor relative to B0. Keep the split, pair sampling, shared training settings, and evaluation procedure consistent across runs.

## Split and leakage controls

- Sort the unique subject IDs and permute them with `numpy.random.default_rng(42)`. Allocate 35 subjects to training, the next 8 to validation, and the last 8 to testing. R2 verifies that every subject and observation key occurs in exactly one partition. The [split manifest](../configs/split_manifest.json) records the exact assignments and counts of 14,000, 3,200, and 3,200 rows.
- In R3, fit the selected scaler on training rows only. Apply the same fitted scaler to held-out enrollment references and verification probes, and save it with the corresponding model artifact. For training, restrict pairs to training subjects. Use validation data for checkpoint and threshold selection.
- For each held-out partition, use sessions 1–4 to build an enrollment reference per subject and sessions 5–8 as probes. A genuine trial claims its own subject's reference. An impostor trial claims a different subject's reference from the same partition. Fix trial construction and record counts before evaluation.
- R2 verifies that each validation and test subject has 200 enrollment observations and 200 verification observations, with chronological session boundaries and no shared rows between windows. All eight sessions are available for training subjects under the later training protocol.
- Treat genuine as the positive class and use scores where larger values indicate greater similarity. Select thresholds on validation data and freeze them before evaluating test data. The B0 policy and enrollment aggregation are specified below.

## Prepared inputs

Each local `*_unscaled.npz` contains the original 31 timing features as a `float64` matrix in CSV column order. Subject, session, repetition, and the two extreme-timing flags are separate arrays. Rows retain their CSV order within each partition. The preparation manifest records the shape, feature order, and dataset SHA-256.

## B0 baseline (R3)

- Use one shared 31-64-32-16 encoder with ReLU after both hidden layers, dropout 0, and L2 normalization of the final embedding. Fit StandardScaler on all 14,000 training rows. Apply it to training features and to both held-out session windows.
- Use AdamW with learning rate 0.001, weight decay 0.0001, batch size 512, seed 42, and at most 25 epochs. Each epoch draws 8,192 genuine and 8,192 impostor index pairs with replacement from training subjects. Genuine pairs use different sessions. Sampling uses a NumPy generator initialized with seed and epoch.
- Train with CosineEmbeddingLoss at margin 0.2. Genuine and impostor targets are +1 and -1. Track loss and ROC-AUC on fixed diagnostic sets of 4,096 pairs per class per partition. Validation diagnostic pairs compare enrollment to later verification rows.
- Average the L2-normalized embeddings of each subject's 200 enrollment observations, then normalize the mean. Score each validation probe against every claimed subject reference using cosine similarity. Compare the probe identity with the claim to label trials. This produces 1,600 genuine and 11,200 impostor comparisons from eight subjects.
- Select the earliest epoch with the highest operational validation ROC-AUC. Stop after five consecutive epochs without improvement. From the selected checkpoint, choose a validation threshold that minimizes the mean of FAR and FRR, favoring the higher threshold on ties. Accept when similarity is at least the threshold. Approximate EER by averaging FAR and FRR at the discrete ROC point where their absolute gap is smallest, favoring the higher threshold on ties.
- Save the state dictionary, scaler statistics, configuration, trial metadata, and figures in ignored local run folders. Reload the checkpoint and scaler, reconstruct validation references, and require scores to match within absolute tolerance `1e-6` and threshold decisions to match exactly. R3 uses only training and validation feature files.

### Verified baseline run

`B0_seed42` ran for 15 epochs and selected epoch 10. Operational validation ROC-AUC was 0.949529. At threshold 0.637449, FAR was 14.83% (1,661 of 11,200 impostor comparisons) and FRR was 5.69% (91 of 1,600 genuine comparisons). The discrete EER estimate was 10.88% at a separate ROC operating point.

Training loss decreased from 0.2861 to 0.1220. After epoch 10, validation pair loss increased from 0.2126 to 0.2333 while training loss continued to fall, which suggests overfitting on this run. Median cosine similarity was 0.8630 for genuine comparisons and 0.2521 for impostor comparisons, with overlap between their distributions. These outcomes describe validation on one fixed phrase and eight unseen subjects. The threshold is intended for benchmark comparison.


The full run used Python 3.11.17 and PyTorch 2.11.0+cu128 on an NVIDIA GeForce RTX 4060 Laptop GPU. A fresh-kernel CUDA repetition from the notebooks directory produced identical validation scores, best epoch, and threshold. A separate one-epoch CPU smoke test verified the CPU path and artifact reload. The run record stores the resolved settings and dependency versions.

## Evaluation

| Metric | Interpretation |
| --- | --- |
| FAR | Fraction of impostor trials accepted at a given threshold |
| FRR | Fraction of genuine trials rejected at a given threshold |
| EER | Error rate at or near the ROC operating point where FAR and FRR meet |
| ROC-AUC | Area under the ROC curve, summarizing ranking of genuine versus impostor trials across thresholds |

Report FAR and FRR at the frozen validation threshold. Test EER and ROC-AUC summarize the test scores across thresholds. Analyze errors by verification session and subject using the frozen decision policy. Record the commit, data hash, split manifest, configuration, seed, run identifier, checkpoint path, and metric definitions.

This is the planned Cadensig methodology. The [CMU source study](https://www.cs.cmu.edu/~keystroke/) defines its own anomaly-detector evaluation.
