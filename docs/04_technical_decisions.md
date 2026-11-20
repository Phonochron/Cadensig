# Technical decisions

## ADR 001 — Notebook-first research workflow

**Status:** Accepted for R1.

**Decision:** Use numbered notebooks with portable configuration and explicit file inputs between stages.

**Context:** The coursework requires an inspectable, reproducible Jupyter workflow.

**Alternatives:** A single notebook or a Python package with notebook wrappers.

**Rationale:** Separate research responsibilities keep each stage small and let readers inspect it independently.

**Consequences:** Each notebook will load its own dependencies and persisted inputs. Shared settings live in config, and later changes to stage outputs must account for downstream consumers.

## ADR 002 - Subject-disjoint, unscaled data preparation

**Status** - Accepted and verified in R2.

**Decision** - Split by subject, keep unscaled timing matrices in CSV order, and store metadata and outlier flags separately. Keep valid extreme and negative UD values. Fit the experiment-specific scaler on training data during R3.

**Context** - The study evaluates unseen subjects and compares StandardScaler with RobustScaler on the same population.

**Alternatives** - A row-level split, outlier removal, or scaling all partitions during preparation.

**Rationale** - A subject split keeps identities out of other partitions. Retaining flagged rows preserves the evaluation population. Training-only scaler fitting keeps held-out observations out of preprocessing statistics.

**Consequences** - Later notebooks read the frozen split and unscaled files. Each run must fit, reuse, and retain its scaler with the model artifact.

## Template

- **Decision** — State the chosen approach.
- **Context** — Describe the problem and constraints.
- **Alternatives** — List the approaches considered.
- **Rationale** — Explain the trade-off behind the choice.
- **Consequences** — Record the implications for implementation and review.
- **Status** — Proposed, accepted, or superseded.
