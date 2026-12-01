# Cadensig

Cadensig is a local research demo for keystroke dynamics. Make a practice profile, record a phrase, and compare a later attempt with your own reference after the password check. Open **Test Model** to run the trained B0 model on recorded CMU samples.

## Run the demo

Install Python 3.11 and uv, then run this from the project root.

```sh
uv run --locked --group app uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Cadensig on localhost](http://127.0.0.1:8000/). Select **ID** or **EN**, then open **Practice** and set a demo password and phrase. The profile and typing reference last until the tab is refreshed or closed. To run B0, restore the files listed in the [app setup guide](app/README.md#benchmark-files).

## Main findings

B0 reached **0.9530 test ROC-AUC**, **14.21% false accepts**, and **8.06% false rejects** at its fixed validation threshold on eight held-out CMU participants. The study compares B0 with robust scaling (E1) and dropout (E2). The practice profile compares typing measurements within the browser. B0 evaluates CMU recordings of one fixed phrase. [Protocol and test results](docs/03_experiment_protocol.md#final-test-results)

## Research workflow

The notebooks audit the [CMU dataset](data/README.md), split participants, train the Siamese MLP, and evaluate the frozen models. Install the notebook dependencies with `uv sync --locked --group notebooks` and select the project environment as the VS Code kernel.

| Notebooks | Task |
| --- | --- |
| [00](notebooks/00_dataset_audit.ipynb) and [01](notebooks/01_data_preparation.ipynb) | Audit data and prepare participant-disjoint splits |
| [02](notebooks/02_baseline_model.ipynb), [03](notebooks/03_scaling_experiment.ipynb), [04](notebooks/04_regularization_experiment.ipynb) | Train the baseline and compare scaling and dropout |
| [05](notebooks/05_model_evaluation.ipynb) and [06](notebooks/06_error_analysis.ipynb) | Evaluate the frozen models and analyze errors |
| [99](notebooks/99_quality_checks.ipynb) | Document quality checks |

Follow-up work covers [repeated participant splits](docs/07_stage4_b0_cv.md), [enrollment size and model variants](docs/08_stage5_b0_variants.md), and [browser timing and pilot preparation](docs/09_stage6_live_validation.md). See [maintenance](docs/06_maintenance.md) for reproducing R5 and the [AI usage log](docs/05_ai_usage_log.md) for assisted work and verification.

COMP6826001 Deep Learning, BINUS University, 2026/2027.
