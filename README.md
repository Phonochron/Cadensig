# Cadensig

Cadensig is a research prototype for verifying a claimed identity from the timing of a fixed typing phrase. Knowing a password alone gives no information about who typed it. This study asks whether keystroke timing can provide an additional verification signal.

**Academic context:** COMP6826001 Deep Learning, BINUS University, academic year 2026/2027.

## Research plan

The proposed Siamese MLP uses the same encoder for enrollment and probe samples. A similarity score compares the resulting embeddings, and a validation-selected threshold determines whether to accept the claim. The study will measure verification performance on unseen subjects, compare scaling and dropout independently, and inspect false accepts and false rejects.

| Run | Setting | Scaler | Dropout |
| --- | --- | --- | --- |
| B0 | Baseline | StandardScaler | 0 |
| E1 | Scaling | RobustScaler | 0 |
| E2 | Regularization | StandardScaler | 0.25 |

The initial plan uses a subject-disjoint 35/8/8 train, validation, and test split with seed 42. Enrollment uses sessions 1–4 and verification uses sessions 5–8. The [experiment protocol](docs/03_experiment_protocol.md) defines the leakage boundaries and planned metrics.

## Dataset and setup

The project uses the CMU Keystroke Dynamics Benchmark Dataset published by Kevin S. Killourhy and Roy A. Maxion. Follow the [local dataset instructions](data/README.md) to place the original CSV before rerunning the R2 notebooks. [Official CMU benchmark](https://www.cs.cmu.edu/~keystroke/).

Use Python 3.11 and the Python and Jupyter extensions for VS Code. From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Select the `.venv` interpreter and notebook kernel in VS Code. Markdown notebooks can be viewed before installing research dependencies. Dependency resolution and version locking are pending.

## Repository

| Path | Purpose |
| --- | --- |
| `configs/` | Project settings, experiment variants, and split manifest |
| `data/` | Dataset documentation and local raw, interim, and processed data |
| `notebooks/` | Research workflow and quality-check plan |
| `artifacts/` | Local models, metrics, and generated figures |
| `docs/` | Problem, dataset, protocol, decisions, AI usage, and maintenance |
| `reports/figures/` | Reviewed figures selected for reporting |
| `app/` | Future demonstration scope |
| `.github/workflows/` | Repository structure and notebook format checks |
| `.vscode/` | Portable workspace settings |

## Notebook workflow

| Notebook | Responsibility |
| --- | --- |
| [00_dataset_audit](notebooks/00_dataset_audit.ipynb) | Verify dataset provenance, schema, and integrity |
| [01_data_preparation](notebooks/01_data_preparation.ipynb) | Create and verify subject splits and prepare features |
| [02_baseline_model](notebooks/02_baseline_model.ipynb) | Define the shared encoder and train B0 |
| [03_scaling_experiment](notebooks/03_scaling_experiment.ipynb) | Compare E1 with B0 |
| [04_regularization_experiment](notebooks/04_regularization_experiment.ipynb) | Compare E2 with B0 |
| [05_model_evaluation](notebooks/05_model_evaluation.ipynb) | Evaluate verification under the frozen protocol |
| [06_error_analysis](notebooks/06_error_analysis.ipynb) | Analyze errors and session-to-session robustness |
| [99_quality_checks](notebooks/99_quality_checks.ipynb) | Document structural and reproducibility checks |

## Status and limitations

R1 established the repository foundation. R2 verified the dataset and froze the subject split. Run notebooks 00 and 01 to regenerate the local audit and unscaled partitions. R3 trained and validated the B0 Siamese MLP baseline. Run notebook 02 with a Python environment that has PyTorch to regenerate its local checkpoint and validation diagnostics. R4 ran the controlled E1 scaling and E2 dropout experiments against B0. Run notebooks 03 and 04 with the verified local B0 artifacts to reproduce the validation comparison. Final test evaluation and the application are future work.

This prototype is for coursework and research. Its scope is a single fixed phrase and a controlled benchmark cohort. Generalization across devices, phrases, and populations and suitability for production authentication remain untested. The source-code license decision is pending.
