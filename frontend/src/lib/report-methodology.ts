export const METHODOLOGY_TEXT = `ConcurrencyAgent is an LLM-guided concurrency bug detection tool. It uses a large language model to predict
dangerous thread interleavings in C/C++ programs, then verifies those predictions using formal verification tools.
The LLM does not confirm bugs — it only guides the search space. All results are verified by deterministic tools.

The pipeline works in iterative rounds:
1. The LLM analyzes the source code and predicts which thread interleavings are likely to trigger bugs.
2. Based on these predictions, the system either injects delays (TSan mode), enforces a deterministic schedule
   (Controlled mode), samples from probability distributions (Probabilistic mode), or transforms atomic orderings
   (GenMC/Nidhugg modes).
3. The instrumented program is compiled and executed inside Docker containers using formal tools.
4. If no bug is found, the tool's output is fed back to the LLM as evidence for refining its prediction.
5. This loop repeats for a configurable number of rounds.

Verification tools used:
- ThreadSanitizer (TSan): Detects data races and use-after-free bugs at runtime using shadow memory tracking.
- GenMC: A stateless model checker that exhaustively explores thread interleavings under weak memory models (RC11, SC, TSO).
- Nidhugg: A DPOR-based model checker that systematically explores thread schedules under TSO/SC/PSO memory models.

All detection results represent actual bugs confirmed by these tools, not LLM speculation.`

export const METHODOLOGY_HTML = METHODOLOGY_TEXT
  .split('\n\n')
  .map((p) => `<p>${p.replace(/\n/g, ' ')}</p>`)
  .join('\n')
