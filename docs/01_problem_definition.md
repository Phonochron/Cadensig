# Problem definition

A fixed phrase supplies the text for a credential check. Cadensig studies whether timing features from that phrase can help verify a claimed identity when every participant knows the same phrase.

The intended users are students and researchers studying behavioral verification. An enrolled participant and a later claimant are simulated roles for benchmark evaluation.

## Research questions

1. How well can a Siamese MLP distinguish genuine from impostor probes for subjects absent from training?
2. How does robust scaling affect verification compared with standard scaling?
3. How does encoder dropout affect verification under the same protocol?
4. Which sessions and subjects contribute the most verification errors?

The proposed model embeds enrollment and probe samples with a shared encoder and compares them by similarity. The [experiment protocol](03_experiment_protocol.md) defines how to evaluate the resulting scores.

The benchmark covers a fixed phrase and one recruitment setting. Device changes, other phrases, population coverage, and real-world authentication behavior require separate evidence. This coursework prototype addresses offline verification.
