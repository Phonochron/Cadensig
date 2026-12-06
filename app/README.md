# Cadensig app guide

## Run locally

Install Python 3.11 and uv. Run from the repository root.

```sh
uv run --locked --group app uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Cadensig](http://127.0.0.1:8000/). Press Ctrl+C in the terminal to stop it. If `.venv` already holds the original research environment, set `UV_PROJECT_ENVIRONMENT` to a separate environment path. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

For a hosted instance, set `CADENSIG_ALLOWED_HOSTS` to the public hostname, without a scheme or port. Separate multiple hostnames with commas. Start Uvicorn on `0.0.0.0` and the port assigned by the host. Restore the benchmark files below in the runtime environment before starting the service. The source repository does not include these files.

## Practice profile

Choose **ID** or **EN**. In **Latihan** or **Practice**, enter a password for the demo and generate or type a practice phrase. Record that phrase three times using a physical keyboard and press and release Enter at the end of each recording. When the reference is ready, choose **Bandingkan Ketikan** or **Compare Typing** and enter the same password to record a comparison.

The result explains the largest difference and shows two aligned timing traces. Open **Rincian Waktu** or **Timing Details** to see key holds and release-to-next-press intervals in milliseconds. Each reference value is the median of three recordings. **Ubah Frasa** or **Change Phrase** replaces the reference after three new recordings. Switching language preserves the registered phrase.

The practice profile uses a salted password verifier and in-memory timing references in the browser. Refreshing or closing the tab clears the profile. The practice flow is a local demo. Its timing result describes differences between recordings.

## Benchmark files

The benchmark files are not committed to this public repository. The hosted demo downloads them from a private Vercel Blob store, checks the bundle hash, and fails closed if anything is missing. The [root README](../README.md#benchmark-assets-are-not-in-this-repository) explains that path.

Restore the following files from the research backup at their exact paths. Keep the original split manifest bytes and restore the pinned hashes. The practice profile can run independently from these files.

| File | Purpose |
| --- | --- |
| `configs/benchmark.json`, `configs/evaluation_lock.json`, `configs/split_manifest.json` | Pin the R5 summary, model, threshold, and held-out sample order |
| `artifacts/metrics/R5_final/evaluation_summary.json` | Connect the frozen evaluation with its inputs |
| `artifacts/models/B0_seed42/best.pt`, `artifacts/models/B0_seed42/scaler.json` | Restore the B0 model and training-fitted scaler |
| `data/processed/test_unscaled.npz` | Supply the retained CMU test samples |
| `artifacts/metrics/R5_final/B0_test_trials.csv`, `artifacts/metrics/R5_final/subject_bootstrap_summary.csv` | Supply the distribution, error examples, and exploratory intervals |

Open **Uji Model** or **Test Model**, choose a scenario, and run inference. **Sample Settings** lets you choose the claimed identity, typist, session, and attempt. The simulated login assumes a correct password. Device confirmation is scripted and follows the source identity.

The B0 service scales 31 ordered features, encodes them on CPU, and compares the result with the mean enrollment embedding for the claimed identity. The pinned cosine threshold determines the model decision. The proof from R5 covers the fixed CMU phrase and eight held-out identities. Live browser equivalence and practical authentication remain unvalidated. [B0 protocol](../docs/03_experiment_protocol.md#final-test-results) · [Browser timing and pilot](../docs/09_live_validation.md)

Model output is served by `POST /api/benchmark/verify`. Metadata and readiness come from `GET /api/model`, `GET /api/health`, and `GET /api/benchmark/identities`. The archived evidence is served by `GET /api/benchmark/summary`. The batch screen draws 10 owner and 10 other-person comparisons. Its CSV covers the benchmark attempts completed in this tab.

## Verify the app

Install Node.js 20 or newer for the capture tests. The default pytest checks use synthetic model inputs. Run R5 checks with the original benchmark files and browser checks with Chrome.

```sh
uv run --locked --group test ruff check app
uv run --locked --group test python -m pytest -q
uv run --locked --group test python -m pytest -q -s -m r5
uv run --locked --group browser python app/tests/browser_check.py
```

Set `CADENSIG_QA_URL` if the server uses a port other than 8000. Add `--screenshots` to retain browser check views under `artifacts/figures/R6_demo/`. The browser check covers session enrollment, the password gate, phrase changes, both languages, benchmark inference and error replay, batch export, and failure recovery.

The original R6 review replayed 102 archived B0 decisions on CPU with zero decision changes and a maximum score difference of `1.453e-7`. On the reviewed local CPU, median initialization was 16.76 ms and the median service call was 0.421 ms for an owner sample and 0.342 ms for another-person sample. These are historical measurements of the benchmark path.
