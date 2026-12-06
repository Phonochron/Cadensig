# Tahap 5 · Paired B0 experiments

This follow-up evaluates one change at a time using the [Tahap 4 protocol](07_b0_cross_validation.md). The [study manifest](../configs/stage5_b0_study.json) fixes the variants and random draws. This study uses the original two split seeds, five folds per split and two training seeds. Each fold has separate training, validation and outer-test identities. The enrolled references still use sessions 1–4 and verification uses sessions 5–8. The original R5 model remains the reference for the demo.

## Comparisons

| Experiment | Single change relative to B0 with 200 enrollment observations |
| --- | --- |
| Enrollment size | Use 5, 10, 20 or 50 samples per identity. Use three seeded draws and reuse prefixes so each smaller set is contained in the next size. Average the draws within each fold and training seed before comparing. |
| Z-norm | Standardize scores per claimed identity with the mean and population SD of impostor scores from training-subject probes. Enrollment remains 200 samples. |
| Top-5 | Average the five highest individual template cosine scores per claim. Use the same 200 enrollment observations. |
| Signed-log | Transform each timing feature with sign(x) × log(1 + abs(x)) in seconds, preserving the sign of negative intervals. Refit the scaler on the transformed training rows. |
| Dropout | Train separate encoders with 0.10 and 0.25 dropout. |
| Patience | Extend the validation early-stopping patience from 5 to 10 epochs with the same 25-epoch budget. |
| Contrastive loss | Use squared distance for genuine pairs and a squared margin hinge with margin 1.0 for impostor pairs. Keep the same pair sampler. |
| Weight decay | Increase AdamW weight decay from 0.0001 to 0.001. |
| Two-seed ensemble | Average the two B0 cosine scores per trial, then select one threshold for the combined scores on validation. |
| Classical baseline | Use negative Manhattan distance to the mean enrollment template in training-standardized feature space. Use the same trials and enrollment size. |

All thresholds use validation only. At each target FAR, select the threshold with the lowest validation FRR among points that meet the cap. When several thresholds tie, favor the higher threshold. Each variant is paired against B0 on the same split, fold and training seed. Manhattan and the ensemble produce one estimate per fold and compare against the mean of the two separate B0 runs on that fold. Report the achieved FAR and FRR together. Lower FRR can coincide with higher test FAR.

## Observed results

The study completed on an NVIDIA GeForce RTX 4060 Laptop GPU with Python 3.11.17 and PyTorch 2.11.0+cu128. It trained six variants across 20 matched fold/seed runs, for **120 training runs**. The table shows mean outer-test FAR and FRR at the thresholds selected in validation.

| Method | Test ROC-AUC | Target FAR 1%, actual FAR / FRR | Target FAR 5%, actual FAR / FRR |
| --- | ---: | ---: | ---: |
| B0 · mean, 200 samples | 0.90978 | 1.43% / 67.63% | 5.49% / 41.34% |
| Top-5, 200 samples | 0.91979 | 1.36% / 60.36% | 6.00% / 34.68% |
| Two-seed ensemble | 0.92155 | 1.29% / 62.16% | 5.63% / 36.13% |
| Z-norm | 0.90539 | 1.35% / 71.59% | 5.86% / 43.02% |
| Signed-log | 0.91244 | 1.57% / 65.62% | 5.75% / 39.68% |
| Dropout 0.10 | 0.87602 | 1.31% / 77.68% | 5.62% / 52.76% |
| Dropout 0.25 | 0.85318 | 1.09% / 83.57% | 5.00% / 63.17% |
| Patience 10 | 0.91048 | 1.36% / 68.78% | 5.33% / 42.51% |
| Contrastive loss | 0.91275 | 1.22% / 71.44% | 5.59% / 42.06% |
| Weight decay 0.001 | 0.90859 | 1.46% / 67.34% | 5.57% / 41.34% |
| Classical Manhattan | 0.85078 | 1.09% / 74.95% | 5.04% / 53.46% |

Top-5 reduced FRR by **7.27 pp** at the 1% validation target while mean test FAR fell by **0.07 pp**. The ensemble reduced FRR by **5.47 pp** there and mean test FAR fell by **0.14 pp**. Both mean test FARs still exceeded 1%. At the 5% validation target, both lowered FRR and increased mean test FAR. Signed-log likewise traded lower FRR for higher FAR at both targets. Z-norm and both dropout configurations increased FRR at the monitored targets. The study does not establish how those changes behave under different devices, datasets, loss configurations, or dropout rates.

### Enrollment curve

| Samples per identity | Test ROC-AUC | Target FAR 1%, actual FAR / FRR | Target FAR 5%, actual FAR / FRR |
| --- | ---: | ---: | ---: |
| 5 | 0.89120 | 1.40% / 72.86% | 5.83% / 46.43% |
| 10 | 0.90189 | 1.40% / 69.01% | 5.76% / 43.31% |
| 20 | 0.90561 | 1.46% / 68.82% | 5.73% / 42.45% |
| 50 | 0.90912 | 1.42% / 68.38% | 5.54% / 41.41% |
| 200 | 0.90978 | 1.43% / 67.63% | 5.49% / 41.34% |

At the 5% validation target, 50 samples gave **41.41% FRR** and 200 gave **41.34% FRR**. Reducing to five samples raised FRR to **46.43%**. These observations use archived CMU samples. The same subjects contribute to multiple folds, repeats and seeds, so the averages describe the observed trade-offs. They are not independent measurements of field performance.

## Verification

The audit reconstructed **1,320 validation thresholds and corresponding error counts** and checked **840 paired rows**. It replayed the inference-only comparisons with the Tahap 4 checkpoints and verified that extended patience matched the baseline throughout the shared training epochs. Ruff and synthetic numerical checks passed. The 104 Tahap 4 artifacts and all checked R5 hashes matched. PyTorch printed a read-only array warning while converting grid indices. They are used for lookup, and the independent replay reproduced the operating points.

## Reproduce and inspect

Restore the original local CMU CSV and the Tahap 4 study directory. Use the recorded GPU software stack for comparison with the results below. The locked CPU environment can also run the experiment into a separate study directory.

```sh
python -m experiments.b0_variant_study
```

Local results are ignored by Git under `artifacts/metrics/stage5_b0_variants_v1/`. The output contains `study.json`, `operating_points.csv`, `paired_deltas.csv`, `summary.csv`, `enrollment.png`, and the trained variant checkpoints, scaler parameters, histories and scores. Completed training runs can resume with the same study configuration and provenance. Use a different study ID after changing the design or the environment.
