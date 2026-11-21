# Changelog

## [Unreleased]

### Added

- R1 repository structure and eight Markdown-only notebook skeletons.
- Project and experiment configuration templates and a pending split manifest.
- Dataset handling, experiment protocol, decision, AI usage, and maintenance documentation.
- Git exclusions, Python 3.11 environment guidance, VS Code settings, and a structural validation workflow.
- R2 dataset audit with checksum, schema, timing consistency, coverage, and outlier checks. The notebook generates local JSON and figures.

- R3 B0 Siamese MLP with deterministic pair sampling, validation-based checkpoint and threshold selection, and verified local model/scaler reload.

### Changed

- Verified and recorded the deterministic 35/8/8 subject split. Data preparation regenerates unscaled feature matrices with separate metadata and outlier flags.
- Documented the measured audit results and training-only scaling contract. Both R2 notebooks ran in fresh kernels, and repeated preparation produced equivalent arrays.
- Recorded the B0 validation run and the metric-learning decision in the protocol and technical decision log.
