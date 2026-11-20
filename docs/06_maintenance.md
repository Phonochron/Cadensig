# Maintenance

- Keep notebook numbering and responsibilities aligned with the root README. Run research notebooks top to bottom in a fresh kernel once they contain code. Load configuration and inputs explicitly from workspace-relative paths.
- Use the recommended Python 3.11 environment. Add dependencies to `requirements.txt` only when a notebook needs them. Record resolved versions after verifying a runnable research environment.
- Record the source and hash of the local dataset. Keep raw files unchanged. Rebuild interim and processed data from documented inputs.
- Store generated checkpoints, metrics, and plots under `artifacts/`. Tie them to a run ID, commit, dataset hash, split, configuration, and seed. Put reviewed, shareable figures under `reports/figures/`.
- Before committing, inspect the diff for dataset rows, generated outputs, secrets, absolute paths, and changes to split or threshold logic. Commit notebooks with output cells cleared. Update the protocol and changelog when the research workflow changes.
- Review the structure and notebook-format workflow in `.github/workflows/notebook-check.yml`. It requires Python and `nbformat` and validates notebook files without opening a kernel. Use `99_quality_checks.ipynb` for the separate audit plan.
