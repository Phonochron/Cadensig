# Dataset documentation

The CMU Keystroke Dynamics Benchmark Dataset was collected by Kevin S. Killourhy and Roy A. Maxion for their DSN 2009 study. Participants typed the same phrase in eight sessions with 50 repetitions each. The expected 51 participants yield 20,400 observations. [Official benchmark documentation](https://www.cs.cmu.edu/~keystroke/).

| Column or group | Meaning |
| --- | --- |
| `subject` | Participant identifier. IDs can have gaps. |
| `sessionIndex` | Session number from 1 through 8 |
| `rep` | Repetition number from 1 through 50 within a session |
| `H.*` | Time from a key press to its release |
| `DD.*` | Time between consecutive key presses |
| `UD.*` | Time from a key release to the next key press |

The 31 timing features are measured in seconds. Negative UD values can occur when the next key is pressed before the previous key is released. For each matching transition, the preceding key's hold time plus UD should approximately equal DD within rounding tolerance.

## Verified R2 audit

- Input SHA-256 is `b11d23538b1865fa6ecf4e8b78567caa312e9c1027604bb022fcc6ad7eaa7a33`.
- The CSV has 20,400 rows and 34 columns. The 31 timing columns appear in their original order and consist of 11 H, 10 DD, and 10 UD features.
- Each of the 51 subjects has 8 sessions and 400 observations. Each subject/session has 50 repetitions, and each session has 2,550 observations across subjects.
- The audit found zero missing values, zero non-finite timings, and zero duplicate `(subject, sessionIndex, rep)` keys.
- Across the 10 timing transitions, the largest `|DD - (H + UD)|` error was about 8.88e-16 seconds, with zero violations at the 0.000150001-second tolerance. The tolerance allows the combined rounding of three values reported to four decimal places.

Timing values span -0.2358 to 25.9873 seconds. There are 189 rows (0.926%) with at least one timing above 2 seconds and 13 rows (0.064%) above 5 seconds. Both counts use all 20,400 rows. There are 22,118 negative values (10.842% of UD entries) across 11,065 rows. Overlapping key presses can explain negative UD. The preparation keeps all valid values and records separate Boolean flags for the two extreme-timing thresholds.

Extreme values may influence means and variances. This benchmark does not establish the causes of individual extremes, and the original manual download date is unknown. The audit notebook writes aggregate distributions by feature, subject, and session to the local `artifacts/metrics/dataset_audit.json`. Keep the original CSV read-only and follow the [download and handling instructions](../data/README.md).

The study's recruitment and fixed phrase limit generalization. The source paper's evaluation protocol differs from Cadensig's planned subject-disjoint protocol. Direct comparisons require comparable evaluation conditions.
