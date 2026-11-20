# Dataset handling

Use the CSV from the [official CMU Keystroke Dynamics Benchmark Dataset page](https://www.cs.cmu.edu/~keystroke/). Select the comma-separated version manually and save it unchanged as `data/raw/DSL-StrongPasswordData.csv`.

Expect 20,400 rows, 51 subjects, eight sessions per subject, and 50 repetitions per session. The table has three metadata columns (`subject`, `sessionIndex`, `rep`) and 31 numeric timing features across Hold (H), Down-Down (DD), and Up-Down (UD).

In R2, record the source URL, download date, and local SHA-256. Use the hash to identify the exact file across runs. Check column names, numeric values, row and group counts, and uniqueness of each subject/session/repetition key before preparation. See the [dataset documentation](../docs/02_dataset_documentation.md) for schema and integrity details.

| Directory | Contents |
| --- | --- |
| `raw/` | Original, unchanged CSV |
| `interim/` | Regenerable intermediate data |
| `processed/` | Prepared features and other regenerable experiment inputs |

Keep these data files local. Keystroke timings are behavioral biometric data. Avoid sharing raw rows or attempting to identify participants. Check redistribution terms before any redistribution.

Cite Kevin S. Killourhy and Roy A. Maxion, “Comparing Anomaly-Detection Algorithms for Keystroke Dynamics,” DSN 2009, pp. 125–134. Describe Cadensig's evaluation protocol when reporting results. [Original paper](https://www.cs.cmu.edu/~keystroke/KillourhyMaxion09.pdf).
