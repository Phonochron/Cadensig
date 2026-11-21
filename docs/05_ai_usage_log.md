# AI usage log

Record each substantive use of AI and the student's decision about how to use its output.

| Tool | Purpose | Project component | Output used | Verification method | Student decision |
| --- | --- | --- | --- | --- | --- |
| OpenAI Codex | Scaffold the R1 repository | Notebooks, configuration, documentation, and CI | R1 scaffold | Notebook schema, configuration, and structural checks | Pending student review |
| OpenAI Codex | Implement and verify R2 | Dataset audit, preparation notebooks, and split manifest | Notebook code and R2 documentation | Fresh-kernel runs, identical splits and arrays on rerun, and raw checksum checks | Approved recording AI assistance and committing R2 |
| OpenAI Codex | Implement and validate the R3 B0 baseline | Baseline notebook, shared configuration, artifacts, and protocol | Notebook code and documented validation results | Fresh CUDA run and same-seed repetition, one-epoch CPU smoke test, train-only scaler, pair checks, validation metrics, and model/scaler reload | Student review of the baseline method and limitations is pending |
| OpenAI Codex | Verify R3 and clear stale execution output | R2 notebooks, B0 artifacts, and experiment status | Notebook cleanup and status updates | Fresh R2 kernels, source and input checks, and inference-only reload against 12,800 recorded B0 decisions | Approved the R3 commit and GitHub publication |
| OpenAI Codex | Implement and validate the R4 controlled experiments | E1/E2 notebooks, run artifacts, and protocol | Experiment code and measured comparison | Independent fresh kernels, B0 pair-index and trial checks, validation metric recalculation, and checkpoint/scaler reload | Pending student review |
| OpenAI Codex | Refine R4 environment compatibility | E1/E2 notebooks and reproducibility documentation | Split protocol and environment checks, plus measured CPU reruns | Fresh CPU kernels, simulated hash and protocol mismatches, within-run reload, and original artifact hash comparison | Pending student review |
| _Tool and date_ | _Reason for using it_ | _Files or workflow_ | _Output adopted or adapted_ | _Review or check performed_ | _Accepted, revised, or rejected with reason_ |
