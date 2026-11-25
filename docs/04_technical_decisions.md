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

## ADR 003 - Siamese MLP metric learning baseline

**Status** - Implemented and validated for B0 in R3.

**Context** - Cadensig verifies claims for subjects absent from encoder training.

**Decision** - Train a shared MLP on genuine and impostor pairs with normalized embeddings and cosine embedding loss. Use enrollment references and cosine scores for verification.

**Alternatives** - A fixed 51-class identity classifier or a distance-based verifier over hand-designed features.

**Rationale** - Metric learning scores similarity to an enrollment reference, so a newly enrolled subject need not have a class in the training set. A fixed 51-class head would use a different, closed-set task and would require labels for the held-out identities.

**Consequences** - Compare variants using the same disjoint split, sampling protocol, and validation operating-point rule. Store the training-fitted scaler alongside the selected encoder.

**Known limitations** - The architecture, margin, and sampling balance are initial choices. Repeated probes are dependent, the validation set contains eight people, and the benchmark uses one controlled phrase. B0 does not establish superiority over simpler verification methods.

## ADR 004 - Controlled preprocessing and regularization experiments

**Status** - E1 and E2 implemented and validated in R4.

**Context** - Compare scaler choice and hidden-layer dropout under the frozen B0 verification protocol.

**Hypotheses** - Median and IQR scaling may change sensitivity to extreme values. Hidden-layer dropout may reduce the diagnostic train/validation gap.

**Alternatives** - Change both factors together or sweep scaler and dropout settings. A combined change would obscure which factor drove the result. A sweep would require a separate selection protocol.

**Controls** - Change only the scaler in E1 and only dropout in E2. Keep the initialization rule, pair indices, loss, optimizer, training budget, trial identities, and validation selection rules fixed. Reuse the named, hash-checked B0 definitions. Keep the executable experiment entry points in independent notebooks.

**Consequences** - Save each variant separately with its fitted scaler, checkpoint, and trial records. Use the same measurements for comparison and verify persisted inference independently.

**Reproduction check** - Require equal initial-weight hashes when recorded environments match. Record environment and numerical differences when they differ. Reject disagreements in frozen data, resolved training settings, pair indices, trial identities, or validation policies in either case. Cross-environment reproductions use separate run IDs.

**Limitations** - One seed and eight validation subjects support an exploratory comparison. Shared validation selection makes held-out evaluation a separate stage.

## ADR 005 - Preselected model and locked final test evaluation

**Status** - The frozen protocol was executed from commit `5a29d20`. Final test results and error analysis were independently checked. Student review of the final report remains pending.

**Context** - R5 assesses trained encoders on eight identities held out from training and validation.

**Decision** - Preselect B0 and retain E1 and E2 as secondary comparisons. Freeze the three original checkpoints, scalers, thresholds, splits, and analysis plan in the evaluation lock.

**Rationale** - B0 led the original validation comparison under both enrollment ROC-AUC and balanced error. The original runs depend on the exact CRLF split bytes, so a path-specific Git attribute preserves the manifest. Lock v2 pins the normalized executable cell sources in Git and in the working notebook. Device arithmetic caused small CPU score differences and one E2 decision change at the threshold. The replay applies a bounded cross-environment policy and records the differences while retaining strict identity, artifact, and threshold checks. See the [pre-test protocol](03_experiment_protocol.md#pre-test-integrity).

**Alternatives** - Recalibrating on test or selecting whichever model leads the test table would use the holdout for model development.

**Consequences** - The three models used identical held-out trials, and error analysis used saved decisions and inherited timing flags. B0 remained the preselected primary model. It recorded 14.21% FAR and 8.06% FRR at its frozen threshold. The [final R5 results](03_experiment_protocol.md#final-test-results) support a controlled research demo. Operational authentication readiness remains unverified.

**Risks and limitations** - Small cohorts, shared references, one historical fixed phrase, and a single validation threshold per model constrain interpretation. Reproducible offline measurements do not establish application latency, security, or usability.

## ADR 006: Local Research Demonstration and Browser-Capture Boundary

**Context** - R5 measured a single fixed phrase on eight held-out CMU identities. Live browser events introduce a different clock, hardware and input pipeline. The benchmark schema includes a composite Shift.r key.

**Decision** - Run FastAPI on loopback and restore the original B0 encoder and scaler on CPU. Verify the R5 summary, lock, test NPZ and original artifacts before serving deterministic benchmark attempts. Keep references and features server-side. Capture the public challenge only inside the focused live field and retain measurements in tab memory.

**Alternatives** - A replay of stored scores would omit model inference. Applying the CMU threshold to browser input would require a validated event mapping and an independently calibrated enrollment and evaluation protocol.

**Benefits and limitations** - The same interface demonstrates a reproducible research result and lets students explore key overlap locally. Desktop Chrome was exercised with automated events. Human usability, cross-device browser timing and operational authentication remain unverified.

**Maintenance** - Restore original local artifacts when moving the app. A future research release with different artifacts requires a reviewed provenance update and replay comparison. Run the service, API, capture and browser checks described in the [application guide](../app/README.md).

## Template

- **Decision** — State the chosen approach.
- **Context** — Describe the problem and constraints.
- **Alternatives** — List the approaches considered.
- **Rationale** — Explain the trade-off behind the choice.
- **Consequences** — Record the implications for implementation and review.
- **Status** — Proposed, accepted, or superseded.
