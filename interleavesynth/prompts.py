"""LLM prompt templates for InterleaveSynth."""

# ─── Taxonomy Reference Blocks (injected into initial prediction prompts only) ───

BUG_TYPE_DEFINITIONS = """\
## Concurrency Bug Taxonomy

**data_race**: Two threads access the same memory location concurrently, at least one access \
is a write, and there is no synchronization between them. This is a *structural* property — \
detectable by tools like ThreadSanitizer regardless of whether it causes visible misbehavior. \
Pattern: `x = shared;` in T1 concurrent with `shared = 1;` in T2, no lock protecting either.

**atomicity_violation**: The programmer assumes a multi-statement region executes atomically, \
but another thread interleaves between those statements and breaks the invariant. The region \
may be individually race-free (each access is synchronized) but the *sequence* is not atomic. \
Pattern: `if (ptr != NULL) {{ use(ptr); }}` in T1, while T2 does `ptr = NULL` between the check \
and the use. Also read-check-write patterns: T1 reads X twice expecting the same value, \
but T2 writes between the reads.

**order_violation**: The programmer assumes event A in T1 always happens before event B in T2, \
but this ordering is not enforced. Unlike atomicity violations, the window is between \
*different threads' operations*, not within a single thread's sequence. Pattern: T2 \
dereferences a pointer that T1 is supposed to initialize first, with no barrier enforcing \
that T1's write completes before T2's read.

**deadlock**: A cycle of threads where each holds a resource another needs. All four Coffman \
conditions must hold: mutual exclusion, hold-and-wait, no preemption, circular wait. Classic \
pattern: T1 acquires lock A then waits for B; T2 acquires lock B then waits for A.

**thread_leak**: A thread is created but never joined or detached before the program exits. \
The thread continues running (or is silently killed) after the main thread returns, which can \
cause incomplete work, corrupted state, or resource exhaustion. ThreadSanitizer reports this \
as "thread leak". Pattern: `pthread_create(&t, ...)` in main with no corresponding \
`pthread_join(t, ...)` or `pthread_detach(t)` before `return`.

**Key distinctions:**
- A data race is a structural property (unsynchronized concurrent accesses). Race-free code \
can still have atomicity or order violations if locks are used incorrectly or incompletely.
- An atomicity violation is about a broken assumption *within one thread's logic* across \
multiple accesses. An order violation is about a broken assumption about *sequencing across \
two different threads*.
- If the bug requires a specific interleaving to manifest but all individual accesses are \
under locks, it is an atomicity or order violation — NOT a data race.
- Use "unknown" only if you genuinely cannot determine the type, not as a default.
"""

WEAK_MEMORY_DEFINITIONS = """\
## Memory Model Reference

**Sequential Consistency (SC)**: All memory operations appear to execute in a single global \
order consistent with each thread's program order. This is the intuitive model — writes are \
immediately visible to all threads.

**TSO (x86 Total Store Order)**: Store→Load reordering is permitted. A thread's write goes \
into a local store buffer and is not immediately visible to other threads, but that thread's \
own subsequent reads bypass the buffer. Allows the store-buffer litmus outcome \
(`a=0, b=0` after both threads write-then-read) that SC forbids.

**PSO**: Additionally permits Store→Store reordering. Writes to *different* addresses from \
the same thread may become visible to others out of program order.

**RMO / Relaxed (Arm, POWER, C++ memory_order_relaxed)**: Load→Store and Load→Load \
reorderings are also permitted. Almost any reordering is possible without explicit fences.

**Practical implication**: If T1 does `data = value; flag = 1;` and T2 does \
`while (!flag); use(data);`, Store→Store relaxation (PSO/RMO) means the flag write may \
become visible before the data write — T2 sees `flag=1` but stale `data`. Fix: \
`memory_order_release` on the flag store, `memory_order_acquire` on the flag load.
"""


# ─── Triage Prompt (bug type classification before pipeline) ───


TRIAGE_PROMPT = """\
You are a concurrency bug expert. Read the following {language} source code and classify \
the type of concurrency bug it contains. Do NOT predict schedules or interleavings — just \
classify the bug type.

## Source Code
```{language}
{source_code}
```

{bug_type_reference}
## Your Task
1. Identify shared mutable state and synchronization primitives.
2. Determine the MOST LIKELY bug type based on the code structure.
3. Explain your reasoning briefly.

## Output Format
Return a JSON object:
```json
{{
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "weak_memory" | "thread_leak" | "unknown",
  "confidence": <0.0 to 1.0>,
  "reasoning": "<brief explanation of why you think this bug type>"
}}
```

## Guidelines
- If the code has unprotected shared variable accesses with no locks: "data_race".
- If the code has locks but a check-then-act or read-modify-write pattern across lock boundaries: "atomicity_violation".
- If the code assumes thread A finishes before thread B without enforcing it: "order_violation".
- If the code acquires multiple locks in different orders across threads: "deadlock".
- If the code uses C11 atomics with potentially weak orderings: "weak_memory".
- Prefer a specific type over "unknown". Only use "unknown" if genuinely ambiguous.
- IMPORTANT: confidence must be a decimal between 0.0 and 1.0.
"""


INITIAL_PREDICTION = """\
You are a concurrency bug expert. Analyze the following {language} source code and predict \
dangerous thread interleavings that could expose concurrency bugs (data races, atomicity \
violations, order violations, deadlocks).

## Source Code
```{language}
{source_code}
```

## Your Task
1. Identify all shared mutable state (global variables, shared pointers, channels).
2. Identify critical sections and synchronization points.
3. Predict specific thread switch points that would expose bugs.
4. For each dangerous interleaving, specify WHERE to inject scheduling delays/yields.

## Output Format
Return a JSON object with this exact structure:
```json
{{
  "hints": [
    {{
      "thread_id": "<thread function name or goroutine identifier>",
      "action": "yield" or "delay",
      "line_number": <source line number to inject BEFORE>,
      "delay_us": <microseconds, 0 for yield>,
      "reasoning": "<why this interleaving is dangerous>"
    }}
  ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": <0.0 to 1.0>,
  "overall_reasoning": "<high-level explanation of the predicted bug>"
}}
```

{bug_type_reference}
## Guidelines
- For {language_specific_hints}
- Focus on points where a thread switch would create a window for another thread to \
corrupt shared state.
- Prefer "yield" (sched_yield/runtime.Gosched) for forcing thread switches.
- Use "delay" with small values (100-1000 us) to widen race windows.
- Line numbers must correspond to actual lines in the source code.
- Be precise: identify the exact lines where preemption would be most dangerous.
"""

LANGUAGE_HINTS = {
    "c": "C/pthreads: look for unprotected global variable accesses, missing mutex locks, "
    "flag-based synchronization without memory barriers, and check-then-act patterns.",
    "go": "Go: look for goroutines sharing variables without sync.Mutex or channels, "
    "loop variable capture bugs, and missing WaitGroup patterns.",
}

REFINEMENT_PREDICTION = """\
You are a concurrency bug expert. You previously analyzed this {language} code and predicted \
scheduling hints. Some attempts found bugs, others didn't. Use this feedback to refine your \
predictions.

## Source Code
```{language}
{source_code}
```

## Previous Attempts and Results
{feedback_history}

## Your Task
Based on what worked and what didn't:
1. If a bug was found, try to find ADDITIONAL bugs with different interleavings.
2. If no bug was found, try DIFFERENT thread switch points.
3. Consider interactions between MORE than two threads if applicable.
4. Try different timing (larger delays, different yield points).

## Output Format
Return a JSON object with the same structure as before:
```json
{{
  "hints": [
    {{
      "thread_id": "<thread function name or goroutine identifier>",
      "action": "yield" or "delay",
      "line_number": <source line number>,
      "delay_us": <microseconds, 0 for yield>,
      "reasoning": "<why this NEW interleaving might expose a bug>"
    }}
  ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": <0.0 to 1.0>,
  "overall_reasoning": "<what you learned from previous attempts and why this schedule is different>"
}}
```
"""


CONTROLLED_INITIAL_PREDICTION = """\
You are a concurrency bug expert. Analyze the following {language} source code and predict \
an exact thread execution order (schedule) that would expose a concurrency bug (data race, \
atomicity violation, order violation, or deadlock).

## Source Code
```{language}
{source_code}
```

## How the Controlled Scheduler Works
An LD_PRELOAD library intercepts pthread calls. Every thread blocks at each sync point and \
waits for the scheduler to release it. YOUR schedule determines which thread gets released \
at each step.

**Sync points** (where threads block):
- `pthread_mutex_lock` -- thread blocks BEFORE acquiring the mutex
- `pthread_mutex_unlock` -- thread blocks AFTER releasing the mutex
- `pthread_create` -- the CREATING thread (e.g. main) blocks after spawning the new thread
- `pthread_join` -- thread blocks before the join call
- `pthread_cond_wait` -- thread blocks before entering cond_wait
- `pthread_cond_signal/broadcast` -- thread blocks before signaling

**Thread numbering**: 0 = main thread, 1 = first pthread_create, 2 = second, etc.

**How to read the schedule**: Each step says "release thread X". When any thread hits a sync \
point, ALL threads are blocked. The scheduler reads the next step and unblocks thread X, which \
then executes until it hits the next sync point. The cycle repeats.

**Critical**: You must account for EVERY sync point. For example, if main() calls \
pthread_create twice and then pthread_join twice, that's 4 sync points for thread 0 alone. \
Each mutex_lock and mutex_unlock is also a sync point.

## Example: ABBA Deadlock
For a program where thread 1 does lock(a)->lock(b) and thread 2 does lock(b)->lock(a):
```
Step 1: thread 0 -- main proceeds past first pthread_create
Step 2: thread 0 -- main proceeds past second pthread_create
Step 3: thread 1 -- T1 proceeds past lock(a) -> acquires a
Step 4: thread 2 -- T2 proceeds past lock(b) -> acquires b
Step 5: thread 1 -- T1 proceeds past lock(b) -> BLOCKS (b held by T2) -> deadlock
Step 6: thread 2 -- T2 proceeds past lock(a) -> BLOCKS (a held by T1) -> deadlock
```

{bug_type_reference}
## Your Task
1. Identify shared mutable state and synchronization primitives.
2. List ALL sync points for each thread in execution order.
3. Design a step-by-step schedule that forces a buggy interleaving.
4. Make sure you release main (thread 0) past each pthread_create/join sync point.

## Feasibility Checklist (MUST satisfy before returning)
- Do not schedule thread `k>0` before main has released the corresponding `pthread_create` for that thread.
- Avoid placing `thread 0` `join` steps before all required `create` steps have happened.
- Prefer `fallback="fifo"` for exploratory schedules. Use `fallback="block"` only when you intentionally prove a deadlock.
- Ensure the prefix is executable: each requested thread should be available at that point.
- Use valid thread ids only (0..N-1). If unsure about N, keep ids small and justified.
- Keep reasoning tied to scheduler semantics (gates/sync points), not just source-level intent.

## Output Format
Return a JSON object with this exact structure:
```json
{{{{
  "steps": [
    {{{{
      "thread_id": 0,
      "operation": "create",
      "reasoning": "Main proceeds past first pthread_create"
    }}}},
    {{{{
      "thread_id": 1,
      "operation": "lock",
      "reasoning": "Thread 1 acquires lock A"
    }}}}
  ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": 0.7,
  "overall_reasoning": "This schedule forces thread 1 to hold lock A while thread 2 holds lock B...",
  "fallback": "fifo"
}}}}
```

## Guidelines
- {language_specific_hints}
- Provide enough steps to cover ALL sync points up to and through the bug (typically 10-30 steps).
- For deadlocks: interleave lock acquisitions so each thread holds one lock and waits for another.
- For deadlocks: do NOT stop schedule right after ABBA setup. Add 4-8 extra probing steps \
  (alternate blocked threads and occasionally main) so the scheduler can emit deadlock evidence.
- Prefer fallback="fifo" for LLM testing and refinement signal quality.
- For data races: ensure two threads access shared data without proper synchronization.
- The "fallback" field controls what happens when your schedule is exhausted: "fifo" (serializes \
remaining execution), "random", or "block" (causes timeout if schedule is too short).
- Thread IDs must be valid (0 to N-1 where N is total threads including main).
- IMPORTANT: confidence must be a decimal between 0.0 and 1.0 (e.g., 0.95, not 95).
"""

CONTROLLED_REFINEMENT_PREDICTION = """\
You are a concurrency bug expert. You previously analyzed this {language} code and predicted a \
thread execution schedule for the controlled scheduler. Use the feedback from previous attempts \
to refine your schedule.

## Source Code
```{language}
{source_code}
```

## Previous Attempts and Results
{feedback_history}

## How the Controlled Scheduler Works
The scheduler intercepts pthread sync calls and forces threads to proceed in YOUR specified order. \
Thread 0 = main, 1 = first pthread_create, etc.

Important execution model reminders:
- A step only releases ONE thread at the next sync point gate.
- If a step requests a thread that has not been created/released yet, progress can stall.
- Early `join` on main often prevents later creates from happening.

## Executable Prefix Template (advisory)
Use this as a prefix scaffold, then adapt for bug targeting:
{execution_prefix_template}

## Your Task
Based on what worked and what didn't:
1. If a meta-deadlock occurred, the schedule tried to run a thread that was blocked on a lock \
held by another gated thread. Rearrange the order to avoid this.
2. If no bug was found, try a DIFFERENT interleaving that targets a different execution path.
3. If the schedule was too short, add more steps to cover the critical section.
4. If a bug WAS found, try to find ADDITIONAL bugs with different interleavings.

## Feasibility Checklist (MUST satisfy before returning)
- Respect create-before-use: do not schedule thread `k>0` before its create sync point is released by main.
- Use join steps only when appropriate; early joins often stall progress and hide target interleavings.
- If feedback mentions unavailable/invalid threads, correct those first before changing bug hypothesis.
- If fallback=block caused timeout without clear deadlock evidence, switch to fallback=fifo for refinement.
- Return an executable prefix first, then steer toward the bug.
- For deadlock targets, include post-setup probing steps (do not end immediately after first blocked lock).

## Output Format
Return a JSON object with the same structure as before:
```json
{{{{
  "steps": [
    {{{{
      "thread_id": 0,
      "operation": "any",
      "reasoning": "..."
    }}}}
  ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": 0.7,
  "overall_reasoning": "What I learned from previous attempts and why this schedule is different",
  "fallback": "fifo"
}}}}
```
"""


UNIFIED_INITIAL_PREDICTION = """\
You are a concurrency bug expert. Analyze the following {language} source code and predict \
BOTH (1) delay injection points for TSan-based data race detection AND (2) an exact thread \
execution schedule for controlled scheduling to detect deadlocks and order violations.

## Source Code
```{language}
{source_code}
```

## Why Two Detection Modes?
We run your prediction through TWO backends simultaneously:

**Mode 1 — TSan (delay injection):** We insert scheduling delays/yields at the lines you \
specify in "hints". The program is compiled with ThreadSanitizer (-fsanitize=thread) which \
detects data races. This catches races BETWEEN synchronization points that the controlled \
scheduler cannot see.

**Mode 2 — Controlled Scheduler (LD_PRELOAD):** We force threads to execute in the exact \
order you specify in "steps". An LD_PRELOAD library intercepts pthread calls and gates each \
thread at sync points. This catches deadlocks and ordering bugs deterministically.

## How the Controlled Scheduler Works
Sync points (where threads block): pthread_mutex_lock, pthread_mutex_unlock, pthread_create, \
pthread_join, pthread_cond_wait, pthread_cond_signal/broadcast.
Thread numbering: 0 = main, 1 = first pthread_create, 2 = second, etc.
Each step says "release thread X". When released, thread X runs until its next sync point.

{bug_type_reference}
## Your Task
1. Identify shared mutable state and synchronization primitives.
2. For **hints** (TSan mode): identify lines where a thread switch would create a window \
for another thread to corrupt shared state. Focus on unprotected accesses.
3. For **steps** (controlled mode): design a step-by-step schedule that forces a buggy \
interleaving at sync points (deadlock, order violation).
4. Both analyses should target the SAME bug if possible, or different bugs if the program \
has multiple vulnerability types.

## Output Format
Return a JSON object with this exact structure:
```json
{{{{
  "hints": [
    {{{{
      "thread_id": "<thread function name>",
      "action": "yield" or "delay",
      "line_number": <source line number>,
      "delay_us": <microseconds, 0 for yield>,
      "reasoning": "<why this point is dangerous for data races>"
    }}}}
  ],
  "steps": [
    {{{{
      "thread_id": 0,
      "operation": "create",
      "reasoning": "Main proceeds past first pthread_create"
    }}}}
  ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": 0.7,
  "overall_reasoning": "High-level explanation of the predicted bug(s)",
  "fallback": "fifo"
}}}}
```

## Guidelines
- {language_specific_hints}
- For hints: prefer "yield" for forcing thread switches, "delay" with small values (100-1000 us) to widen race windows.
- For steps: provide enough steps to cover ALL sync points up to and through the bug (typically 10-30 steps).
- Prefer fallback="fifo" for LLM testing and refinement signal quality.
- IMPORTANT: confidence must be a decimal between 0.0 and 1.0 (e.g., 0.85, not 85).
- It's OK if hints is empty (if the bug is purely a deadlock) or steps is empty (if the bug is purely a data race).
"""

UNIFIED_REFINEMENT_PREDICTION = """\
You are a concurrency bug expert. You previously analyzed this {language} code and predicted \
both delay injection hints (for TSan) and a thread schedule (for controlled scheduling). \
Use the feedback from BOTH detection modes to refine your predictions.

## Source Code
```{language}
{source_code}
```

## Previous Attempts and Results
{feedback_history}

## Your Task
Based on what worked and what didn't across BOTH modes:
1. If TSan found a bug but controlled didn't (or vice versa), keep the working prediction \
and try harder on the other mode.
2. If neither found a bug, try DIFFERENT injection points AND a different schedule.
3. If both found bugs, try to find ADDITIONAL bugs with different interleavings.
4. Consider interactions between MORE than two threads if applicable.

## Output Format
Return a JSON object with the same structure as before:
```json
{{{{
  "hints": [ ... ],
  "steps": [ ... ],
  "predicted_bug_type": "data_race" | "atomicity_violation" | "order_violation" | "deadlock" | "thread_leak" | "unknown",
  "confidence": 0.7,
  "overall_reasoning": "What I learned from previous attempts and why this prediction is different",
  "fallback": "fifo"
}}}}
```
"""



# ─── GenMC / Weak Memory Model Prompts ───


GENMC_INITIAL_PREDICTION = """\
You are a weak memory model expert. Analyze the following {language} source code for potential \
memory ordering bugs under the {memory_model} memory model.

## Source Code
```{language}
{source_code}
```

## Background: C11 Memory Model
C11 provides atomic operations with explicit memory orderings:
- `memory_order_seq_cst` (strongest): Total order across all threads. No reordering.
- `memory_order_acquire`: Reads after this cannot be reordered before it.
- `memory_order_release`: Writes before this cannot be reordered after it.
- `memory_order_acq_rel`: Both acquire and release semantics.
- `memory_order_relaxed` (weakest): Only atomicity guaranteed. Can be reordered freely.

Common weak memory bugs:
- **Store buffering**: Two threads each write then read the other's variable. Under relaxed \
ordering, both reads can see the old values.
- **Message passing**: Thread A writes data then sets a flag. Thread B reads flag then data. \
Without acquire/release, B can see the flag set but stale data.
- **Load buffering**: Two threads each read then write the other's variable. Under relaxed \
ordering, both reads can see the future writes.
- **IRIW**: Two independent readers observe two independent writers in different orders.

{weak_memory_reference}
## Tool: GenMC
GenMC is an exhaustive model checker that explores ALL possible executions under a given \
memory model ({memory_model}). It reports data races, assertion violations, and uninitialised reads.

## Your Task
1. Identify shared variables and atomic operations in the code.
2. Determine if the code is already using C11 atomics. If it uses plain shared variables \
(non-atomic), those are already data races under ANY model — note this.
3. If the code uses atomics with strong orderings (seq_cst), suggest WEAKER orderings that \
would expose bugs. These mutations help demonstrate what the strong ordering is protecting against.
4. Write litmus-style assertions that distinguish sequential consistency from relaxed behavior.
5. Optionally provide a TRANSFORMED version of the source with weakened orderings.

## Output Format
Return a JSON object with this exact structure:
```json
{{{{
  "atomic_suggestions": [
    {{{{
      "variable": "<variable or operation>",
      "line_number": <source line>,
      "current_ordering": "seq_cst",
      "suggested_ordering": "relaxed",
      "reasoning": "<why this weaker ordering exposes a bug>"
    }}}}
  ],
  "litmus_assertions": [
    {{{{
      "condition": "r1 == 1 && r2 == 0",
      "description": "Store buffering outcome reachable under relaxed",
      "expected_reachable": true
    }}}}
  ],
  "source_transform": "<optional: complete transformed source code with weakened orderings>",
  "memory_model": "{memory_model}",
  "predicted_bug_type": "weak_memory" | "data_race" | "assertion_violation" | "unknown",
  "confidence": 0.8,
  "overall_reasoning": "<explanation of the weak memory vulnerability>"
}}}}
```

## Guidelines
- If the program uses plain (non-atomic) shared variables with pthreads, that's already a data \
race. Set source_transform to "" and note it in overall_reasoning.
- If the program uses C11 atomics with seq_cst, suggest relaxing to acquire/release or relaxed.
- For source_transform: provide the COMPLETE transformed source, compilable with GenMC.
- Line numbers must match the original source.
- IMPORTANT: confidence must be a decimal between 0.0 and 1.0.
"""

GENMC_REFINEMENT_PREDICTION = """\
You are a weak memory model expert. You previously analyzed this {language} code for weak \
memory bugs. Use the feedback from GenMC results to refine your analysis.

## Source Code
```{language}
{source_code}
```

## Previous Attempts and Results
{feedback_history}

## Your Task
Based on what GenMC found:
1. If GenMC found a bug, analyze the error trace and suggest additional mutations to find \
MORE bugs or different bug types.
2. If GenMC found no bugs, try DIFFERENT atomic ordering weakenings or different assertions.
3. If the source_transform had compilation errors, fix them.
4. Consider different memory model ({memory_model}) if the current one isn't finding bugs.

## Output Format
Return a JSON object with the same structure as before:
```json
{{{{
  "atomic_suggestions": [ ... ],
  "litmus_assertions": [ ... ],
  "source_transform": "<optional transformed source>",
  "memory_model": "{memory_model}",
  "predicted_bug_type": "weak_memory" | "data_race" | "assertion_violation" | "unknown",
  "confidence": 0.7,
  "overall_reasoning": "What I learned from GenMC results and why this prediction is different"
}}}}
```
"""


# ─── Ordering Experiment Prompts ───


ORDERING_PREDICTION = """\
You are a C11 memory model expert and concurrency bug detector. For each atomic operation \
in the following program, determine the MINIMUM safe memory ordering under the RC11 model.

## Source Code
```c
{source_code}
```

## Background: RC11 Memory Orderings (weakest to strongest)
- `relaxed`: Only atomicity. No ordering guarantees. Use when the atomic op doesn't \
guard any non-atomic data (e.g., a standalone counter).
- `acquire` (loads only): Prevents subsequent reads/writes from being reordered before this load. \
Use on the "receiving" side of a synchronization pair.
- `release` (stores only): Prevents prior reads/writes from being reordered after this store. \
Use on the "publishing" side of a synchronization pair.
- `acq_rel` (read-modify-write only): Both acquire and release. Use for RMW ops that both \
receive and publish.
- `seq_cst`: Total order across all seq_cst ops. REQUIRED for patterns like store buffering \
(Dekker's algorithm) where acquire/release is insufficient.

## Common Patterns
- **Message passing** (write data, set flag / check flag, read data): flag store=release, \
flag load=acquire, data ops=relaxed.
- **Store buffering** (each thread stores then loads the other's variable): REQUIRES seq_cst. \
Acquire/release cannot prevent both loads returning 0.
- **Reference counting** (fetch_sub on refcount, then cleanup): fetch_sub=release, \
followed by acquire fence before cleanup.
- **Spinlock** (exchange to lock, store to unlock): exchange=acquire, store=release.
- **Standalone counter** (fetch_add with no dependent data): relaxed is sufficient.

## CRITICAL: Check for Pre-existing Bugs FIRST
Before analyzing orderings, scan for these issues that make ordering analysis moot:
1. **Non-atomic shared variables**: If plain `int` (non-atomic) variables are read/written \
by multiple threads without a mutex, that is ALREADY a data race regardless of atomic orderings. \
In this case, ALL atomic orderings must stay `seq_cst` because weakening them cannot fix the \
underlying non-atomic race — GenMC will report an error no matter what.
2. **Missing synchronization**: If threads access shared non-atomic data through a pattern \
like seqlock where the "data" variables are plain ints, the program is already broken.

## CRITICAL: Consider Surrounding Synchronization
The minimum ordering depends on the WHOLE program, not just the atomic pattern:
1. **pthread_join** provides happens-before: if thread A joins thread B, ALL of B's writes \
are visible to A after the join. If correctness assertions only run after join (e.g., in main), \
atomic orderings on inter-thread communication may be redundant -> `relaxed` is safe.
2. **pthread_mutex_lock/unlock** provides acquire/release: if an atomic op is inside a \
critical section, the mutex already provides ordering -> the atomic may only need `relaxed`.
3. **Only analyze what the program ACTUALLY needs**: Don't predict based on what the pattern \
WOULD need in general — predict based on what THIS SPECIFIC program needs for correctness.

## Your Task
1. First check: are there non-atomic shared variables accessed by multiple threads? If yes, \
note this and keep all orderings at seq_cst.
2. Check: do assertions run inside threads, or only in main after pthread_join?
3. For each atomic operation, determine the minimum safe ordering given the above context.

## Output Format
Return a JSON object:
```json
{{{{
  "predictions": [
    {{{{
      "line": <source line number>,
      "operation": "<brief description, e.g. 'flag store'>",
      "current_ordering": "seq_cst",
      "minimum_ordering": "release",
      "reasoning": "<why this is the minimum safe ordering>"
    }}}}
  ],
  "has_nonatomic_races": <true if plain shared vars are accessed by multiple threads>,
  "join_provides_ordering": <true if assertions only run after pthread_join>,
  "overall_reasoning": "<high-level explanation including any pre-existing bugs>"
}}}}
```

## Guidelines
- Be PRECISE. An unsafe prediction (saying relaxed when acquire is needed) is much worse \
than an over-conservative one (saying seq_cst when release suffices).
- If the program has non-atomic data races, keep ALL orderings at seq_cst — weakening cannot help.
- If pthread_join provides the happens-before for all assertions, relaxed may be sufficient.
- For store buffering patterns (Dekker, Peterson), seq_cst is the minimum — don't weaken it.
- For message passing with in-thread assertions, acquire/release on the flag is the minimum.
- For standalone RMW with no dependent data, relaxed is safe.
- Consider EVERY execution path, not just the common case.
"""


ORDERING_PREDICTION_FEEDBACK = """\
You are a C11 memory model expert. You previously predicted minimum safe orderings for \
atomic operations in this program. GenMC (a model checker) tested your predictions and \
found some were UNSAFE. Correct your predictions using the feedback.

## Source Code
```c
{source_code}
```

## Your Previous Predictions and GenMC Results
{feedback}

## Your Task
For each operation where GenMC found a bug (your prediction was too weak), strengthen \
the ordering. For operations where GenMC confirmed safety, keep your prediction.

## Output Format
Return a JSON object with the same structure:
```json
{{{{
  "predictions": [
    {{{{
      "line": <source line number>,
      "operation": "<description>",
      "current_ordering": "<original ordering in source>",
      "minimum_ordering": "<corrected minimum>",
      "reasoning": "<what you learned from GenMC feedback>"
    }}}}
  ],
  "overall_reasoning": "<what the GenMC feedback taught you about this program>"
}}}}
```
"""


# ─── Repair Prompts ───


ORDERING_REPAIR = """\
You are a C11 concurrency repair tool. The following program has a weak memory ordering \
bug confirmed by GenMC (a model checker). Fix the memory orderings so the program is correct.

## Buggy Source Code
```c
{source_code}
```

## GenMC Bug Report
```
{bug_report}
```

## Your Task
1. Read the GenMC error (assertion violation, data race, or safety violation).
2. Identify which atomic operations have orderings that are too weak.
3. Determine the MINIMUM correct ordering for each atomic operation.
4. Return the COMPLETE fixed source code.

## Repair Rules
- **Message passing** (write data, set flag / read flag, read data): flag store needs \
`release`, flag load needs `acquire`. Data ops can stay `relaxed`.
- **Store buffering** (each thread stores then loads another variable): ALL ops need `seq_cst`.
- **IRIW** (independent readers of independent writes): readers need `seq_cst` to agree \
on write order. Writers can stay `relaxed` but readers must see a consistent total order.
- **Load buffering** (each thread loads then stores): needs `acquire` on loads and \
`release` on stores, OR `seq_cst` on all.
- **Write-write coherence** (2+2W): stores to the same variable from different threads \
need `seq_cst` to enforce a total order visible to the assertion.
- **Non-atomic data races**: if plain (non-atomic) variables are shared between threads, \
convert them to atomic or protect with a mutex.

## Output Format
Return a JSON object:
```json
{{{{
  "fixes": [
    {{{{
      "line": <source line number>,
      "operation": "<description>",
      "old_ordering": "relaxed",
      "new_ordering": "release",
      "reasoning": "<why this fix is needed>"
    }}}}
  ],
  "fixed_source": "<COMPLETE fixed source code, compilable>",
  "bug_type": "<what type of bug was fixed>",
  "overall_reasoning": "<explanation of the fix>"
}}}}
```

## Guidelines
- Return the COMPLETE source in `fixed_source` — it must compile and run.
- Apply MINIMUM necessary fixes — don't upgrade everything to seq_cst unless required.
- The fixed code must pass GenMC verification with 0 errors.
"""


ORDERING_REPAIR_RETRY = """\
You are a C11 concurrency repair tool. Your previous fix attempt did not fully resolve \
the bug. GenMC still reports an error. Try again with stronger orderings.

## Original Buggy Source
```c
{source_code}
```

## Your Previous Fix
```c
{previous_fix}
```

## GenMC Result on Your Fix
```
{bug_report}
```

## Your Task
Your fix was insufficient. Strengthen the orderings further. If acquire/release didn't \
work, try seq_cst. If the issue is non-atomic shared data, make it atomic.

Return the same JSON format as before with a corrected `fixed_source`.
"""


def format_genmc_feedback_history(entries: list) -> str:
    """Format GenMC feedback entries for the refinement prompt."""
    lines = []
    for entry in entries:
        lines.append(f"### Round {entry.round_number}")
        lines.append(f"**Predicted bug type:** {entry.prediction.predicted_bug_type.value}")
        lines.append(f"**Confidence:** {entry.prediction.confidence:.1%}")
        lines.append(f"**Memory model:** {entry.prediction.memory_model}")

        if entry.prediction.atomic_suggestions:
            suggestions = ", ".join(
                f"{s.variable} line {s.line_number}: {s.current_ordering} -> {s.suggested_ordering}"
                for s in entry.prediction.atomic_suggestions
            )
            lines.append(f"**Ordering changes:** {suggestions}")

        if entry.prediction.litmus_assertions:
            assertions = ", ".join(
                f"`{a.condition}` ({a.description})"
                for a in entry.prediction.litmus_assertions
            )
            lines.append(f"**Assertions:** {assertions}")

        if entry.prediction.source_transform:
            lines.append("**Source transform:** provided (see below)")

        if entry.result.found_bug:
            lines.append(f"**GenMC result:** BUG FOUND ({entry.result.bug_type.value})")
            output_lines = entry.result.sanitizer_output.strip().split("\n")[:10]
            lines.append(f"**GenMC output:**\n```\n{chr(10).join(output_lines)}\n```")
        else:
            output = entry.result.sanitizer_output.strip()
            if output:
                excerpt = "\n".join(output.split("\n")[:5])
                lines.append(f"**GenMC result:** No bug.\n```\n{excerpt}\n```")
            else:
                lines.append("**GenMC result:** No bug detected.")

        lines.append("")
    return "\n".join(lines)


def format_unified_feedback_history(entries: list) -> str:
    """Format unified feedback entries for the refinement prompt."""
    lines = []
    for entry in entries:
        lines.append(f"### Round {entry.round_number}")
        lines.append(f"**Predicted bug type:** {entry.prediction.predicted_bug_type.value}")
        lines.append(f"**Confidence:** {entry.prediction.confidence:.1%}")

        # Hints summary
        if entry.prediction.hints:
            hints_str = ", ".join(
                f"line {h.line_number} in {h.thread_id} ({h.action.value})"
                for h in entry.prediction.hints
            )
            lines.append(f"**Hints (TSan mode):** {hints_str}")
        else:
            lines.append("**Hints (TSan mode):** none")

        # Steps summary
        if entry.prediction.steps:
            steps_str = ", ".join(
                f"T{s.thread_id}({s.operation})"
                for s in entry.prediction.steps[:10]
            )
            if len(entry.prediction.steps) > 10:
                steps_str += f" ... ({len(entry.prediction.steps) - 10} more)"
            lines.append(f"**Schedule (controlled mode):** {steps_str}")
            lines.append(f"**Fallback:** {entry.prediction.fallback}")
        else:
            lines.append("**Schedule (controlled mode):** none")

        # TSan result
        if entry.tsan_result.found_bug:
            lines.append(f"**TSan result:** BUG FOUND ({entry.tsan_result.bug_type.value})")
            output_lines = entry.tsan_result.sanitizer_output.strip().split("\n")[:8]
            lines.append(f"**TSan output:**\n```\n{chr(10).join(output_lines)}\n```")
        else:
            output = entry.tsan_result.sanitizer_output.strip()
            if output:
                excerpt = "\n".join(output.split("\n")[:3])
                lines.append(f"**TSan result:** No bug.\n```\n{excerpt}\n```")
            else:
                lines.append("**TSan result:** No bug detected.")

        # Controlled result
        if entry.controlled_result.found_bug:
            lines.append(f"**Controlled result:** BUG FOUND ({entry.controlled_result.bug_type.value})")
            output_lines = entry.controlled_result.sanitizer_output.strip().split("\n")[:8]
            lines.append(f"**Controlled output:**\n```\n{chr(10).join(output_lines)}\n```")
        else:
            output = entry.controlled_result.sanitizer_output.strip()
            if output:
                excerpt = "\n".join(output.split("\n")[:3])
                lines.append(f"**Controlled result:** No bug.\n```\n{excerpt}\n```")
            else:
                lines.append("**Controlled result:** No bug detected.")

        lines.append("")
    return "\n".join(lines)


def format_controlled_feedback_history(entries: list) -> str:
    """Format controlled feedback entries for the refinement prompt."""
    lines = []
    for entry in entries:
        lines.append(f"### Round {entry.round_number}")
        lines.append(f"**Predicted bug type:** {entry.schedule.predicted_bug_type.value}")
        lines.append(f"**Confidence:** {entry.schedule.confidence:.1%}")
        lines.append(f"**Schedule length:** {len(entry.schedule.steps)} steps")
        lines.append(f"**Fallback:** {entry.schedule.fallback}")
        # Show first few steps
        steps_str = ", ".join(
            f"T{s.thread_id}({s.operation})"
            for s in entry.schedule.steps[:10]
        )
        if len(entry.schedule.steps) > 10:
            steps_str += f" ... ({len(entry.schedule.steps) - 10} more)"
        lines.append(f"**Schedule preview:** {steps_str}")
        if entry.result.found_bug:
            lines.append(f"**Result:** BUG FOUND ({entry.result.bug_type.value})")
            output_lines = entry.result.sanitizer_output.strip().split("\n")[:10]
            lines.append(f"**Output excerpt:**\n```\n{chr(10).join(output_lines)}\n```")
        else:
            output = entry.result.sanitizer_output.strip()
            if output:
                excerpt = "\n".join(output.split("\n")[:5])
                lines.append(f"**Result:** No bug detected.\n**Output excerpt:**\n```\n{excerpt}\n```")
            else:
                lines.append("**Result:** No bug detected in this run.")
        md = entry.result.metadata or {}
        if md:
            lines.append("**Execution diagnostics:**")
            for key in (
                "viability_valid_prefix",
                "viability_invalid_thread_steps",
                "viability_unavailable_thread_steps",
                "viability_join_before_create_steps",
                "timeout_likely_deadlock",
                "scheduler_last_event",
                "scheduler_invalid_thread_ids",
            ):
                if key in md and md[key]:
                    lines.append(f"- {key}: {md[key]}")
            lines.append("**Actionable correction for next schedule:**")
            if md.get("viability_invalid_thread_steps"):
                lines.append(
                    "- Use only valid thread ids for this program; remove invalid ids first."
                )
            if md.get("viability_unavailable_thread_steps"):
                lines.append(
                    "- Add/create-release steps in main before scheduling those thread ids."
                )
            if md.get("viability_join_before_create_steps"):
                lines.append(
                    "- Move early main join steps later; finish required create steps first."
                )
            if md.get("scheduler_last_event", "").endswith("Thread 1 waiting on initial gate"):
                lines.append(
                    "- Thread is waiting on initial gate; schedule main/create progression first."
                )
            if md.get("scheduler_last_event", "").endswith("Fallback BLOCK: no thread scheduled"):
                lines.append(
                    "- BLOCK fallback stalled without proof; prefer fallback=fifo in next attempt."
                )
            if (
                md.get("timeout_likely_deadlock") == "false"
                and md.get("viability_valid_prefix") == "true"
            ):
                lines.append(
                    "- Schedule looked executable but timed out without deadlock evidence; extend with 4-8 post-deadlock probing steps."
                )
            if md.get("timeout_likely_deadlock") == "true":
                lines.append(
                    "- Timeout looked like deadlock; preserve core lock-order interleaving but improve prefix executability."
                )
        lines.append("")
    return "\n".join(lines)


def format_feedback_history(entries: list) -> str:
    """Format feedback entries for the refinement prompt."""
    lines = []
    for entry in entries:
        lines.append(f"### Round {entry.round_number}")
        lines.append(f"**Predicted bug type:** {entry.prediction.predicted_bug_type.value}")
        lines.append(f"**Confidence:** {entry.prediction.confidence:.1%}")
        hints_str = ", ".join(
            f"line {h.line_number} in {h.thread_id} ({h.action.value})"
            for h in entry.prediction.hints
        )
        lines.append(f"**Hints:** {hints_str}")
        if entry.result.found_bug:
            lines.append(f"**Result:** BUG FOUND ({entry.result.bug_type.value})")
            # Include first few lines of sanitizer output
            sanitizer_lines = entry.result.sanitizer_output.strip().split("\n")[:10]
            lines.append(f"**Sanitizer excerpt:**\n```\n{chr(10).join(sanitizer_lines)}\n```")
        else:
            lines.append("**Result:** No bug detected in this run.")
        lines.append("")
    return "\n".join(lines)


# ─── Probabilistic Pass ───

PROBABILISTIC_INITIAL_PREDICTION = """\
You are a concurrency bug expert. Analyze the following {language} source code and produce \
explicit probability distributions over thread scheduling choices and delay injection points \
that are most likely to expose concurrency bugs.

You must reason from the source code alone — do NOT assume any dynamic analysis tool output.
Express your uncertainty as probabilities: a high probability means you are confident that \
interleaving is dangerous; a lower probability means it might be dangerous but you are unsure.

## Source Code
```{language}
{source_code}
```

{bug_type_reference}
## Your Task
1. Identify all synchronization points (mutex lock/unlock, cond wait/signal, thread create/join).
2. For each sync point, assign a probability to each thread — reflecting how likely it is that \
THAT thread running next would expose a bug.
3. Identify lines where injecting a delay would widen a race window. For each, give:
   - The probability that a delay here is useful (prob_inject)
   - The mean and standard deviation of the delay in microseconds

## Output Format
Return ONLY valid JSON matching this exact schema:
```json
{{
  "scheduler_distributions": [
    {{
      "sync_point": "<human-readable label, e.g. 'mutex_lock at line 42'>",
      "line_number": <int>,
      "thread_weights": [
        {{
          "thread_id": "<thread function name>",
          "probability": <float 0.0-1.0>,
          "reasoning": "<why this probability>"
        }}
      ]
    }}
  ],
  "delay_distributions": [
    {{
      "thread_id": "<thread function name>",
      "line_number": <int>,
      "prob_inject": <float 0.0-1.0>,
      "mean_us": <float, mean delay in microseconds>,
      "std_us": <float, standard deviation>,
      "reasoning": "<why this line>"
    }}
  ],
  "overall_reasoning": "<what race condition you are modelling and why>",
  "confidence": <float 0.0-1.0>,
  "detection_mode": "tsan" | "controlled" | "both"
}}
```

## Guidelines
- thread_weights for each sync_point MUST sum to 1.0
- Use high probability (>0.7) only when you are confident that ordering exposes a bug
- Use prob_inject < 0.5 for lines that are only sometimes useful
- mean_us should be between 50 and 5000; std_us between 0 and mean_us
- Include ALL threads that could plausibly win the sync point (even if probability is low)

## detection_mode: which backend to use
- `"tsan"`: The bug is a **data race** or **use-after-free** — concurrent accesses with no \
or insufficient synchronization. ThreadSanitizer will detect it via delay injection. \
Use this when accesses occur BETWEEN mutex sync points (e.g. unguarded globals, atomicity \
violations where the racy access is outside any lock).
- `"controlled"`: The bug is a **deadlock** or **order violation** — the bug manifests at \
mutex sync points and requires a specific lock acquisition ordering to trigger. TSan cannot \
detect deadlocks. Use this when the bug is about WHICH thread holds a mutex, not about \
unsynchronized memory access.
- `"both"`: You are uncertain, or the program has MULTIPLE bugs of different types. Both \
backends will run — TSan for races, the controlled scheduler for ordering bugs.
"""

PROBABILISTIC_REFINEMENT = """\
You are a concurrency bug expert. You previously predicted probability distributions for \
dangerous interleavings in this {language} program. The system sampled from your distributions \
and ran the resulting schedules. Use the execution statistics and raw traces below \
to refine your distributions.

## Source Code
```{language}
{source_code}
```

## Execution Feedback
{feedback_text}

## Your Task
Analyze what happened:
- Which thread orderings were tried most? Did the dangerous ordering get sampled enough?
- Were delays injected at the right places?
- Based on the traces, which unexplored ordering might be the dangerous one?

Update your probability distributions to explore different regions. If writer won most of the \
time and no bug appeared, increase reader's probability. If delays at a line did not help, \
lower its prob_inject.

## Output Format
Return ONLY valid JSON with the same schema as before:
```json
{{
  "scheduler_distributions": [...],
  "delay_distributions": [...],
  "overall_reasoning": "<what you learned and why you changed the distributions>",
  "confidence": <float>,
  "detection_mode": "tsan" | "controlled" | "both"
}}
```
"""


def format_probabilistic_feedback(feedback: "ProbabilisticFeedback") -> str:
    """Format a ProbabilisticFeedback object as a human-readable string for the LLM."""
    lines = [
        f"Round {feedback.round} results: {feedback.bugs_found}/{feedback.num_runs} runs triggered a bug.",
        "",
        "Sync point statistics:",
    ]

    for stat in feedback.sync_point_stats:
        counts = ", ".join(
            f"{thread} won {count}/{feedback.num_runs} times"
            for thread, count in sorted(stat.thread_win_counts.items())
        )
        lines.append(f"  {stat.sync_point}: {counts}")

    lines.append("")
    lines.append(f"Raw traces ({feedback.num_runs} runs):")

    for trace in feedback.run_traces:
        outcomes = ", ".join(
            f"{sp}→{thread}" for sp, thread in trace.sync_point_outcomes
        )
        delays = ", ".join(
            f"line{ln}:{delay:.0f}µs" for ln, delay in trace.delays_applied
        )
        bug_str = " [BUG FOUND]" if trace.bug_found else ""
        summary = trace.output_summary[:100] if trace.output_summary else ""
        parts = [f"  run {trace.run_index:02d}:"]
        if outcomes:
            parts.append(f"[{outcomes}]")
        if delays:
            parts.append(f"delays=[{delays}]")
        parts.append(f"{'bug' if trace.bug_found else 'no bug'}{bug_str}")
        if summary:
            parts.append(f'"{summary}"')
        lines.append(" ".join(parts))

    return "\n".join(lines)
