# Problem definition

## Intended users and problem

The primary intended users are university students who sign in to applications on personal or shared computers. A password check confirms that the person entered the correct text. It gives the application no evidence that the typing pattern matches the legitimate account holder.

## Proposed use case

Cadensig studies whether typing a fixed phrase can provide a supplementary verification signal alongside a password check. An application could compare the timing of a later attempt with a reference collected during enrollment.

## Evaluation scope

The current scope is offline research using the CMU Keystroke Dynamics Benchmark Dataset. Benchmark records provide enrollment and probe samples. The intended student users describe the proposed application context. [Official CMU benchmark](https://www.cs.cmu.edu/~keystroke/).

## Research questions

1. How well can a Siamese MLP distinguish genuine from impostor probes for subjects absent from training?
2. How does robust scaling affect verification compared with standard scaling?
3. How does encoder dropout affect verification under the same protocol?
4. Which sessions and subjects contribute the most verification errors?

The proposed model embeds enrollment and probe samples with a shared encoder and compares them by similarity. The [experiment protocol](03_experiment_protocol.md) defines how to evaluate the resulting scores.

## Limitations

The benchmark covers one phrase and one recruitment setting. How verification would perform across different devices, phrases, and student populations remains open. Production security, real-world effectiveness, and usability with students remain unverified. User testing results are unavailable.
