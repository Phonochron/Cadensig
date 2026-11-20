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

R2 will check provenance, SHA-256, all 34 columns, finite timings, duplicate keys, and subject/session/repetition coverage. Record anomalies and any handling decisions before preparation. Treat the original CSV as read-only and keep derived data local. See the [download and handling instructions](../data/README.md).

The study's recruitment and fixed phrase limit generalization. The source paper's evaluation protocol differs from Cadensig's planned subject-disjoint protocol. Direct comparisons require comparable evaluation conditions.
