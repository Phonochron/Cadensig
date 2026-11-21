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

## Controlled experiments (R4)

E1 replaces StandardScaler with RobustScaler (median centering, IQR from the 25th to 75th percentiles, unit variance disabled). E2 retains StandardScaler and sets dropout to 0.25 after each hidden ReLU. Both scalers fit the 14,000 training rows only. All original observations are retained. Centering can change the sign of a scaled feature.

Both notebooks reuse named functions and the encoder definition from the hash-verified B0 notebook. They never execute its top-level code. The explicit training loop and artifact workflow appear in each experiment notebook to support independent execution. Resolved shared settings, initialization, the sampled indices for each epoch, fixed diagnostic pairs, and all 12,800 validation trial identities match the B0 protocol. Checkpoint selection and the balanced-error threshold use validation only.

### Matched-seed results

| Validation metric | B0 | E1 | E2 | E1 - B0 | E2 - B0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Enrollment ROC-AUC | 0.949529 | 0.932131 | 0.885843 | -0.017398 | -0.063687 |
| Estimated EER | 10.87% | 14.00% | 19.24% | +3.13 pp | +8.37 pp |
| FAR | 14.83% | 17.73% | 22.88% | +2.90 pp | +8.04 pp |
| FRR | 5.69% | 7.44% | 13.31% | +1.75 pp | +7.62 pp |
| Balanced error | 10.26% | 12.58% | 18.09% | +2.33 pp | +7.83 pp |
| Cosine threshold | 0.637449 | 0.640044 | 0.816927 | +0.002596 | +0.179478 |
| Best epoch | 10 | 9 | 2 | -1 | -8 |
| Epochs executed | 15 | 14 | 7 | -1 | -8 |
| Training and validation time (s) | 9.55 | 6.77 | 2.84 | -2.78 | -6.70 |

The difference columns report each variant minus B0. Higher AUC and lower error are desirable. EER is the same discrete ROC approximation used for B0. FAR and FRR use each run's selected threshold. The 1,600 genuine and 11,200 impostor comparisons come from the same eight validation subjects. All runs used Python 3.11.17 and PyTorch 2.11.0+cu128 on the same RTX 4060 Laptop GPU. Durations include the per-epoch validation and reflect different early-stopped epoch counts.

**E1** - The median of the maximum absolute scaled entries on 165 training rows flagged above 2 seconds rose from 8.97 with StandardScaler to 13.53 with RobustScaler. This is consistent with an IQR scale that leaves some extreme values farther from the center in scaled units. Validation pair loss at the selected epoch rose from 0.2126 to 0.2341, despite lower training loss. The median genuine score fell from 0.8630 to 0.8457 and the median impostor score rose from 0.2521 to 0.2705. On the five flagged validation probes, B0 rejected one genuine comparison and E1 rejected zero. Both accepted four of 35 impostor comparisons. This small subgroup and the worse overall validation metrics provide insufficient evidence that RobustScaler improves robustness.

**E2** - Dropout raised the optimization loss at the selected checkpoint (0.2798 versus 0.1418 for B0). Validation pair loss was 0.2159 versus 0.2126. The fixed-pair loss gap (validation minus train, measured with dropout disabled) narrowed from 0.0744 to -0.0205 at the respective checkpoints. The checkpoints occur at different epochs. Both genuine and impostor median scores rose, and validation enrollment AUC declined. The smaller loss gap did not translate into better operational verification in this run.

B0 had the highest validation AUC and lowest balanced error in this comparison. The same eight subjects informed checkpoint selection, threshold selection, and comparison. These single-seed observations leave final comparative performance open for R5. The test partition was excluded from R4. Local artifacts include both checkpoints and scalers, history and validation trial CSVs, a comparison table, and figures. Status metadata was updated after verification.

### Reproducing R4 across environments

The original comparison rejected any initial-weight hash difference between runs. The revised gate always checks the dataset and R2 input hashes, frozen subject split, feature order, shared training settings, variant settings, fixed diagnostics, overlapping epoch pair indices, validation trial identities, and checkpoint and threshold rules.

Matching recorded environments require matching initial-weight hashes. A same-variant rerun in that environment must also match saved validation scores within an absolute tolerance of 1e-6, threshold decisions, and checkpoint selection. With different environments, the report records the changed environment fields and both initialization hashes. It also records the numerical differences against the original run of the same variant. Reloaded checkpoint and scaler decisions must still match within each run. The StandardScaler comparison with B0 allows a tolerance of 1e-12 for float64 rounding across environments.

Both notebooks ran independently in fresh CPU kernels, with four CPU threads and the same Python and PyTorch versions as the original CUDA runs. Initial-weight hashes matched on this hardware. A targeted test with altered version metadata and a mismatched initialization hash checked the cross-environment branch. It also verified that protocol mismatches and a same-environment initialization mismatch are rejected.

| Variant | CUDA run | CPU reproduction | CUDA ROC-AUC | CPU ROC-AUC | Delta ROC-AUC | CPU FAR | CPU FRR | CPU estimated EER | Changed decisions |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E1 | `E1_seed42` | `E1_seed42_02` | 0.932131 | 0.933100 | +0.000969 | 17.54% | 7.06% | 13.62% | 92 of 12,800 |
| E2 | `E2_seed42` | `E2_seed42_02` | 0.885843 | 0.888240 | +0.002398 | 24.43% | 12.12% | 19.06% | 319 of 12,800 |

Changed decisions compare each run at its own validation-selected threshold. Reload reproduced all decisions within each CPU run. CPU reproductions have separate run IDs and the CUDA runs remain the reference results. Additional PyTorch releases were not executed.

## Locked final evaluation (R5)

B0 is the primary model because it had the highest operational validation ROC-AUC and lowest validation balanced error among the original runs. E1 and E2 are predefined secondary comparisons. This decision precedes test access. Review and commit the [evaluation lock](../configs/evaluation_lock.json) with the [evaluation notebook](../notebooks/05_model_evaluation.ipynb) and exact split manifest bytes before scoring the test partition.

| Role | Original run | Frozen threshold |
| --- | --- | ---: |
| Primary | `B0_seed42` | 0.6374485492706299 |
| Secondary | `E1_seed42` | 0.6400443911552429 |
| Secondary | `E2_seed42` | 0.8169265985488892 |

At test time, restore the locked checkpoint and training-fitted scaler for each model. Average and normalize the 200 enrollment embeddings from sessions 1-4 for each identity. Compare the 1,600 later-session probes against all eight claimed references. Per model, the same trial population contains 1,600 genuine and 11,200 impostor comparisons. Accept when cosine similarity meets or exceeds that model's frozen threshold. Report FAR and FRR as the primary operating metrics. Test EER is a separate descriptive ROC statistic.

Resample the eight probe-subject clusters 2,000 times with seed 42 for exploratory percentile intervals. These intervals preserve repeated probes within a cluster and do not fully capture dependence through shared reference profiles. Analyze errors from stored decisions by claim, probe, session, existing timing flags, and proximity to the frozen threshold. Keep trial-level outputs local.

### Pre-test integrity

The three original training records and the evaluation lock identify the same 1,577-byte CRLF split manifest (SHA-256 `989578417a58b987787ea2e3ad3e24723f4c7cf9404ddf38a8a5b87951920790`). The R4 Git blob had LF endings and identical JSON content. Stage `.gitattributes` before running `git add --renormalize -- configs/split_manifest.json`. Verify the exact SHA-256 of the Git blob after staging and again after committing. The attribute preserves the validated bytes across checkout settings.

Lock version 2 hashes the ordered executable cell sources. It normalizes line endings and trailing newlines in each cell and ignores notebook outputs, Markdown, and kernel metadata. The test gate verifies the executable digest at `HEAD` and in the working file, checks the committed lock and exact manifest bytes, and requires a successful validation replay. Any executable revision requires a documented student review and revised lock before first test access.

Dataset identity, split identity, feature order, original artifact hashes, reference and trial construction, and model thresholds are strict in every environment. The original scores must still reproduce their saved metrics within `1e-12`. In a matching recorded environment, replay allows a maximum absolute score drift of `1e-6`, metric drift of `1e-12`, and zero decision changes. Across environments, the score cap remains `1e-6`, absolute ROC-AUC drift must be at most `1e-5`, and at most one of 12,800 decisions per model may change. Both scores of any changed decision must be within `1e-6` of the frozen threshold. The replay logs environment differences, score and metric deltas, and changed trial decisions.

Fresh CUDA replay matched all 12,800 validation scores and all decisions for each model, with zero metric deltas. Fresh CPU replay in the same software environment met the cross-environment limits.

| Model | CPU max absolute score drift | CPU ROC-AUC delta | Changed decisions |
| --- | ---: | ---: | ---: |
| B0 | 3.5762786865234375e-7 | +2.790178577072311e-8 | 0 |
| E1 | 3.5762786865234375e-7 | 0 | 0 |
| E2 | 2.980232238769531e-7 | 0 | 1 |

E2's changed genuine trial was `s016`, session 7, repetition 46. The reference score equaled the frozen threshold of `0.8169265985488892` and the CPU score was `0.8169264793395996`. E2 had one additional false rejection, delta FRR `+0.0006250000000000144` and delta balanced error `+0.0003125000000000211`. All FAR deltas were zero. B0 and E1 had zero FRR and balanced error deltas.

The pre-test run blocked all opens of the test NPZ. The current Git state failed the uncommitted-lock gate as intended. Synthetic snapshots rejected changes to executable logic and to committed split bytes, and accepted incidental kernel metadata changes. Test access awaits student review and commit. Final test metrics remain pending. This historical fixed-phrase benchmark evaluates a supplementary behavioral signal.

## Evaluation

| Metric | Interpretation |
| --- | --- |
| FAR | Fraction of impostor trials accepted at a given threshold |
| FRR | Fraction of genuine trials rejected at a given threshold |
| EER | Error rate at or near the ROC operating point where FAR and FRR meet |
| ROC-AUC | Area under the ROC curve, summarizing ranking of genuine versus impostor trials across thresholds |

Report FAR and FRR at the frozen validation threshold. Test EER and ROC-AUC summarize the test scores across thresholds. Analyze errors by verification session and subject using the frozen decision policy. Record the commit, data hash, split manifest, configuration, seed, run identifier, checkpoint path, and metric definitions.

This is the planned Cadensig methodology. The [CMU source study](https://www.cs.cmu.edu/~keystroke/) defines its own anomaly-detector evaluation.
