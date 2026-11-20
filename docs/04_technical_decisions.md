# Technical decisions

## ADR 001 — Notebook-first research workflow

**Status:** Accepted for R1.

**Decision:** Use numbered notebooks with portable configuration and explicit file inputs between stages.

**Context:** The coursework requires an inspectable, reproducible Jupyter workflow.

**Alternatives:** A single notebook or a Python package with notebook wrappers.

**Rationale:** Separate research responsibilities keep each stage small and let readers inspect it independently.

**Consequences:** Each notebook will load its own dependencies and persisted inputs. Shared settings live in config, and later changes to stage outputs must account for downstream consumers.

## Template

- **Decision** — State the chosen approach.
- **Context** — Describe the problem and constraints.
- **Alternatives** — List the approaches considered.
- **Rationale** — Explain the trade-off behind the choice.
- **Consequences** — Record the implications for implementation and review.
- **Status** — Proposed, accepted, or superseded.
