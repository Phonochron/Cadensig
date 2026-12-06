# Changelog

## [Unreleased]

### Added

- R1 repository structure and eight Markdown-only notebook skeletons.
- Project and experiment configuration templates and a pending split manifest.
- Dataset handling, experiment protocol, decision, AI usage, and maintenance documentation.
- Git exclusions, Python 3.11 environment guidance, VS Code settings, and a structural validation workflow.
- R2 dataset audit with checksum, schema, timing consistency, coverage, and outlier checks. The notebook generates local JSON and figures.

- R3 B0 Siamese MLP with deterministic pair sampling, validation-based checkpoint and threshold selection, and verified local model/scaler reload.

- R4 controlled E1 scaling and E2 dropout experiments with independently verified checkpoints, scalers, and a validation-only comparison.

- R5 locked final evaluation and error analysis, executed from commit `5a29d20`. Saved trial metrics, uncertainty estimates, error tables, and figures were independently checked. The final report records the original model roles, outcomes, and limitations.

- R6 local research application with frozen B0 verification, a browser-only typing lab, regression comparisons to R5, and API and browser checks.

- R6 benchmark replay for recorded false accepts and false rejects, archived score distributions and confidence intervals, a 20-trial demo with session CSV export, and a descriptive live rhythm chart.

- Tahap 4 follow-up with repeated subject-disjoint B0 evaluation, validation-selected low-FAR thresholds and outer-test DET curves.

- Tahap 5 paired B0 ablations with enrollment curves, training and inference variants, and a classical baseline.

- Tahap 6 synthetic keyboard mapping and privacy validation, an aggregate CMU timing check, and a draft physical-keyboard pilot and consent protocol.

- README overview with the live demo link, architecture diagram, screenshots, results, and an explanation of why benchmark assets stay private.

- MIT licence for the source code. The third-party CMU dataset is explicitly excluded.

- JavaScript capture tests in the application CI workflow.

### Changed

- Consolidated application and notebook dependencies in a shared lock. The application logs benchmark startup failures, reads its reviewed R5 digest from configuration, and has artifact-free checks for CI.

- Documented `httpx2` as the package Starlette's `TestClient` expects. Plain `httpx` is deprecated for the test client, so the dependency stays.

- Verified and recorded the deterministic 35/8/8 subject split. Data preparation regenerates unscaled feature matrices with separate metadata and outlier flags.
- Documented the measured audit results and training-only scaling contract. Both R2 notebooks ran in fresh kernels, and repeated preparation produced equivalent arrays.
- Recorded the B0 validation run and the metric-learning decision in the protocol and technical decision log.
- Marked E1 and E2 as completed and validated. Recorded the matched-seed controls, comparison, and limitations.
