# Maintenance

- Keep notebook numbering and responsibilities aligned with the root README. Run research notebooks top to bottom in a fresh kernel once they contain code. Load configuration and inputs explicitly from workspace-relative paths.
- Keep dependencies in `pyproject.toml`. Refresh `uv.lock` with `uv lock` when dependencies change, or use `uv lock --upgrade-package PACKAGE` for a targeted upgrade. Review the lock diff and run the application and notebook checks before sharing.
- Record the source and hash of the local dataset. Keep raw files unchanged. Rebuild interim and processed data from documented inputs.
- Store generated checkpoints, metrics, and plots under `artifacts/`. Tie them to a run ID, commit, dataset hash, split, configuration, and seed. Put reviewed, shareable figures under `reports/figures/`.
- Before committing, inspect the diff for dataset rows, generated outputs, secrets, absolute paths, and changes to split or threshold logic. Commit notebooks with output cells cleared. Update the protocol and changelog when the research workflow changes.
- Review the structure and notebook-format workflow in `.github/workflows/notebook-check.yml`. It requires Python and `nbformat` and validates notebook files without opening a kernel. Use `99_quality_checks.ipynb` for the separate audit plan.

## Verify the final R5 evaluation

The reference run is `R5_final` at commit `5a29d20345a80fd0b1da80eb24722a19ccc93232`. It used Windows, Python 3.11.17, PyTorch 2.11.0+cu128, and an NVIDIA GeForce RTX 4060 Laptop GPU with CUDA 12.8. The run recorded NumPy 2.4.6, pandas 3.0.6, scikit-learn 1.9.1, Matplotlib 3.11.2, and PyYAML 6.0.3 in its evaluation summary. The shared uv lock provides a portable CPU environment for development. Reproducing the original CUDA run requires the recorded environment above.

1. To review the original run, start with `artifacts/metrics/R5_final/evaluation_summary.json`. It records the source commit, input hashes, validation replay, test metrics, and SHA-256 hashes for the metric files and figures in the two `R5_final` directories. The `error_analysis/error_analysis_summary.json` in the metrics directory records the evaluation summary hash and the hashes of the error tables and plots. Review the [reported results](03_experiment_protocol.md#final-test-results) for the rounded values and interpretation.
2. For an authorized replay, use a Git checkout of the reference commit. Place the original CSV at the path in the [dataset instructions](../data/README.md). Restore `preparation_manifest.json`, `train_unscaled.npz`, `validation_unscaled.npz`, and `test_unscaled.npz` under `data/processed/`. Restore the B0, E1, and E2 checkpoints, scalers, run configurations, and validation outputs at the paths listed in the [evaluation lock](../configs/evaluation_lock.json). A source-only ZIP lacks the local inputs and the Git metadata required by the notebook. Retrained checkpoints may have different hashes even if validation results agree.
3. Run [notebook 05](../notebooks/05_model_evaluation.ipynb) in a fresh kernel. It validates the locked inputs and replays validation before opening the test data. Stop on a hash or replay failure and restore the matching inputs from the local research backup. If the original result exists, notebook 05 creates a new ID such as `R5_final_02`. Select that ID in [notebook 06](../notebooks/06_error_analysis.ipynb) before running the error analysis in a fresh kernel.

Keep the original inputs and generated outputs in a local backup outside the source archive. Test inference in the reference report ran on CUDA. The CPU check in the protocol covers validation replay.

## Maintain the benchmark digest

`configs/benchmark.json` binds the demo to a reviewed evaluation summary. Restore the original summary if a local file fails verification. When a future evaluation has been approved for demo use, review its lock, split, input hashes and trial results before measuring its digest. The following command computes the digest for the current R5 summary.

```sh
python -c "from hashlib import sha256; from pathlib import Path; print(sha256(Path('artifacts/metrics/R5_final/evaluation_summary.json').read_bytes()).hexdigest())"
```

To adopt an approved run, update the path and digest together. Run the synthetic tests and the real-data replay. If the run identifier changed, update the replay inputs in the tests and app guide as part of that review.

## Share a source-only ZIP

From the repository root, use `git archive` to export a reviewed commit:

```powershell
git archive --format=zip --output=Cadensig-source.zip HEAD
```

The archive contains files committed at `HEAD`. Review that commit with `git ls-tree -r --name-only HEAD` and inspect the ZIP before sharing. Keep raw and generated datasets, checkpoints, logs, secrets, and notebook outputs containing dataset rows out of shared commits. Git ignore rules apply to untracked files, so check the committed contents as well.
