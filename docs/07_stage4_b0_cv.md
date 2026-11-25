# Tahap 4 · Repeated subject-wise B0 evaluation

This follow-up study measures how the existing B0 method varies across subject assignments and training seeds. It uses the same fixed-phrase CMU dataset and records results under the separate study ID `stage4_b0_cv_v1`. The [frozen R5 result](03_experiment_protocol.md#final-test-results) remains the reference for the demo.

## Protocol

- The [fold manifest](../configs/stage4_b0_cv.json) was recorded before training. Split seeds are **2026 and 2027** and training seeds are **42 and 137**, for 20 complete runs.
- Each repeat assigns all 51 subjects to five disjoint outer test folds. For a given outer fold, the next fold is validation (wrapping at fold 5) and the other three folds are training. Each subject appears in the outer test once for every repeat and training seed. Folds have 30–31 training subjects and 10–11 subjects in each held-out partition.
- The runner checks the original CSV SHA-256, feature order and subject/session/repetition grid. It reuses the verified B0 encoder, training step, pair sampler and balanced operating point. The scaler fits training rows only. Enrollment uses sessions 1–4 and probes use sessions 5–8 for both validation and outer test.
- The earliest epoch with the highest operational validation ROC-AUC wins. For the 1% and 5% FAR targets, choose the validation threshold that minimizes FRR among thresholds meeting the cap. Ties favor the higher threshold. Export the achieved FAR and FRR on outer test at those frozen thresholds. Each DET line is descriptive for one outer run.

## Observed results

The study completed on an NVIDIA GeForce RTX 4060 Laptop GPU with PyTorch 2.11.0+cu128. Mean outer-test ROC-AUC was **0.90978** with descriptive SD **0.02796** and run range **0.85823–0.95159**.

| Validation operating point | Mean validation FAR | Mean outer-test FAR | Mean outer-test FRR | Outer-test FAR range |
| --- | ---: | ---: | ---: | ---: |
| Minimum balanced error | 16.95% | 18.21% | 17.55% | 6.54–31.69% |
| FAR cap 1% | 0.996% | 1.43% | 67.63% | 0.17–3.12% |
| FAR cap 5% | 4.989% | 5.49% | 41.34% | 2.11–9.62% |

The outer-test FAR exceeded the respective validation cap in **13 of 20** runs at 1% and **12 of 20** at 5%. The high FRR at the stricter operating points is a practical limitation of this benchmark setup.

| Split seed | Mean test AUC with training seed 42 | Mean test AUC with training seed 137 |
| --- | ---: | ---: |
| 2026 | 0.90613 | 0.91799 |
| 2027 | 0.91281 | 0.90218 |

The mean absolute AUC difference between training seeds on the same fold was **0.01796** and the maximum was **0.05158**. All summary values are unweighted across runs. Folds, repeats and seeds share participants and training observations, so the SD and range describe observed variability. This is a follow-up on the same CMU dataset. Imitation and cross-device generalization remain untested.

## Run and inspect

Restore the original local CMU CSV using the [dataset instructions](../data/README.md). From the repository root, run with the locked notebook CPU environment or use the recorded CUDA environment for comparison with the GPU results above.

```sh
uv run --locked --group notebooks python experiments/stage4_b0_cv.py
```

Results are saved under `artifacts/metrics/stage4_b0_cv_v1/` and ignored by Git. Root files include `study.json` (provenance), `operating_points.csv` (60 per-run operating points), `summary.csv` (mean, SD, minimum and maximum) and `det.png`. Each run folder includes its subject memberships, metrics, history, checkpoint, fitted scaler and validation/test scores. The runner resumes completed runs with matching provenance. Move a previous result directory to a backup location before running the same study under a different environment.

An independent check reconstructed all 60 thresholds from the saved validation scores and recomputed outer test AUC, error counts and rates. It also checked fold membership, scaler training counts and earliest-best checkpoint selection for every run.
