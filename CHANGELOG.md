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

- R5 evaluation lock and inference-only evaluation and error-analysis notebooks. Pre-test checks verified exact split bytes, the executable code fingerprint, and fresh CUDA and CPU validation replays for all three original runs. The CPU replay recorded one E2 threshold decision change. Test evaluation awaits student review and commit.

### Changed

- Verified and recorded the deterministic 35/8/8 subject split. Data preparation regenerates unscaled feature matrices with separate metadata and outlier flags.
- Documented the measured audit results and training-only scaling contract. Both R2 notebooks ran in fresh kernels, and repeated preparation produced equivalent arrays.
- Recorded the B0 validation run and the metric-learning decision in the protocol and technical decision log.
- Marked E1 and E2 as completed and validated. Recorded the matched-seed controls, comparison, and limitations.
