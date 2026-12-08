# Cadensig

> **A keystroke-dynamics research demo with a browser practice flow and a separately evaluated biometric verifier.**

[Live demo](https://cadensig.vercel.app/) · [Try the two modes](#what-you-can-try) · [Results](#results) · [Run locally](#run-locally) · [Limitations](#limitations)

**Stack:** Python · PyTorch · FastAPI · JavaScript · Jupyter

**Try it online: [cadensig.vercel.app](https://cadensig.vercel.app)**

Cadensig is a research demo that recognises people from the rhythm of their typing. It looks at how long each key is held and how quickly one key follows another, then compares that pattern with a stored reference. Think of it as a second signal after a password check, not a replacement for the password itself.

![Cadensig Test Model screen](docs/images/test-model.png)

## What you can try

- **Practice (Latihan)** — set a demo password and phrase, record it three times, then compare a later attempt with your own reference. Everything stays in the browser tab and is cleared on refresh.
- **Test Model (Uji Model)** — run the frozen B0 model on recorded CMU samples. Choose the claimed identity, the typist, the session, and the attempt, then see the score and the accept/reject decision.

| Practice result | Test Model on mobile |
| --- | --- |
| ![Practice comparison screen](docs/images/practice-result.png) | ![Test Model mobile screen](docs/images/test-model-mobile.png) |

The two screens are deliberately different. **Practice** is a descriptive comparison against your own recordings. **Test Model** is the actual trained model, evaluated on held-out data.

## How it works

```text
Browser
  ├── Practice: keystroke timings ──► local comparison in the tab
  └── Test Model: POST /api/benchmark/verify
                        │
                  FastAPI (app/)
                        │
          hash-checked scaler + B0 encoder (CPU)
                        │
          cosine similarity vs. enrollment reference
                        │
          frozen threshold ──► accept or reject
```

The model is a small Siamese MLP: **31 timing features → 64 → 32 → 16**, with L2-normalised embeddings and a cosine-similarity score. The encoder has only 4,656 parameters. A reference is the normalised mean of the enrolled recordings for the claimed identity, and a fixed validation-selected threshold turns the score into a decision.

## Results

On the locked R5 test set — eight CMU participants never seen during training — the baseline B0 reached:

| Model | Test ROC-AUC | False accepts | False rejects | Balanced error |
| --- | ---: | ---: | ---: | ---: |
| **B0 (primary)** | **0.9530** | **14.21%** | **8.06%** | **11.13%** |
| E1 (robust scaling) | 0.9365 | 18.87% | 9.19% | 14.03% |
| E2 (dropout) | 0.7843 | 41.38% | 17.56% | 29.47% |

The evaluation covers 12,800 comparisons: 1,600 genuine attempts and 11,200 impostor attempts. Errors are concentrated in a few identities, so the aggregate numbers hide real variation. See the [protocol and full test results](docs/03_experiment_protocol.md#final-test-results) for intervals, error analysis, and the operating-point discussion.

## Data and research pipeline

The data is the [CMU Keystroke Dynamics Benchmark](data/README.md): 20,400 rows from 51 participants, 31 timing features, and one fixed phrase. Participants are split **35 train / 8 validation / 8 test** with no overlap. Sessions 1–4 form the enrollment set and sessions 5–8 form the probes.

The notebooks follow the research from start to finish:

| Notebooks | Task |
| --- | --- |
| [00](notebooks/00_dataset_audit.ipynb) and [01](notebooks/01_data_preparation.ipynb) | Audit the data and build participant-disjoint splits |
| [02](notebooks/02_baseline_model.ipynb), [03](notebooks/03_scaling_experiment.ipynb), [04](notebooks/04_regularization_experiment.ipynb) | Train B0 and compare scaling and dropout |
| [05](notebooks/05_model_evaluation.ipynb) and [06](notebooks/06_error_analysis.ipynb) | Evaluate the frozen models and analyse errors |
| [99](notebooks/99_quality_checks.ipynb) | Record repository and reproducibility checks |

Follow-up work covers [repeated participant splits](docs/07_b0_cross_validation.md), [enrollment size and model variants](docs/08_b0_variants.md), and [browser timing and pilot preparation](docs/09_live_validation.md). The [maintenance guide](docs/06_maintenance.md) explains how to reproduce R5, and the [AI usage log](docs/05_ai_usage_log.md) records assisted work and how it was verified.

## Run locally

Install Python 3.11 and [uv](https://docs.astral.sh/uv/getting-started/installation/), then run this from the project root:

```sh
uv run --locked --group app uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000), choose **ID** or **EN**, and start with **Practice**. The practice flow needs no model files. To run **Test Model**, restore the benchmark assets described below.

## Benchmark assets are not in this repository

The trained checkpoint, scaler, held-out samples, and R5 metrics are **not committed** because they contain participant data and large binary files. A clone of this repository can run the practice flow, but **Test Model** stays unavailable until those assets are restored.

The hosted demo does not read them from Git. On startup, `app/services/private_artifacts.py` downloads one fixed ZIP from a private Vercel Blob store using `CADENSIG_BENCHMARK_BLOB_URL` and `BLOB_READ_WRITE_TOKEN`, checks the archive against `CADENSIG_BENCHMARK_BLOB_SHA256`, and only then builds the benchmark service. A missing or tampered bundle fails closed, and `/api/health` reports `ready: false`.

For local work, restore the same files from the research backup at the exact paths listed in the [app setup guide](app/README.md#benchmark-files). The practice profile works without them.

## Project layout

```text
app/            FastAPI service, frozen inference, and the browser UI
notebooks/      Research notebooks 00–06 and quality checks
experiments/    Runners for the Tahap 4 and Tahap 5 follow-up studies
configs/        Dataset, split, experiment, and evaluation-lock configuration
docs/           Problem definition, protocol, decisions, maintenance, and studies
data/           Dataset instructions and locally restored processed arrays
artifacts/      Local checkpoints, metrics, and figures (ignored by Git)
```

## Tests

```sh
uv run --locked --group test ruff check app
uv run --locked --group test python -m pytest -q
node --test app/tests/test_capture.mjs
uv run --locked --group test python -m pytest -q -s -m r5
uv run --locked --group browser python app/tests/browser_check.py
```

The default pytest suite uses synthetic inputs, so it runs without the private assets. The `r5` marker and the browser check need the restored benchmark files and Chrome.

## Limitations

- B0 is evaluated on one fixed phrase, one split, and eight held-out participants. That is enough for a controlled course project, not for production authentication.
- Impostors are zero-effort: they type the same phrase without trying to imitate anyone. A motivated attacker is out of scope.
- At strict false-accept targets, the false-reject rate becomes impractical. The [cross-validation study](docs/07_b0_cross_validation.md) shows this trade-off directly.
- Browser timings are not yet proven equivalent to the CMU recording setup, so live and benchmark scores should not be treated as interchangeable. See [live validation](docs/09_live_validation.md).
- The practice profile is descriptive and is not a trained verifier.

## License

The source code in this repository is released under the [MIT License](LICENSE). The CMU Keystroke Dynamics Benchmark dataset is third-party material and is **not** covered by that licence; it is not included here and remains subject to its own terms.

---

COMP6826001 Deep Learning, BINUS University, 2026/2027.
