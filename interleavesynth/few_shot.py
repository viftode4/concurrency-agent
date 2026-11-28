"""Few-shot examples for LLM prompts.

Curated examples from ground truth benchmarks where the tool works well.
Each example shows a short source snippet and the correct prediction JSON,
giving the LLM a concrete template to follow.
"""

from __future__ import annotations

from .schemas import BugType

# Format: (pass_name, bug_type) -> formatted example string
# Each example is ~300-500 tokens. Only included in initial predictions.

_EXAMPLES: dict[tuple[str, BugType], str] = {
    ("tsan", BugType.DATA_RACE): """\
## Example: Data Race Detection
Source (simplified):
```c
int shared = 0;
void *writer(void *arg) { shared = 42; return NULL; }
void *reader(void *arg) { int x = shared; return NULL; }
// main: pthread_create(writer), pthread_create(reader), join both
```
Correct prediction:
```json
{
  "hints": [
    {"thread_id": "writer", "action": "yield", "line_number": 2, "delay_us": 0,
     "reasoning": "Yield before write to shared to let reader execute concurrently"},
    {"thread_id": "reader", "action": "delay", "line_number": 3, "delay_us": 100,
     "reasoning": "Delay before read to widen the race window with writer"}
  ],
  "predicted_bug_type": "data_race",
  "confidence": 0.95,
  "overall_reasoning": "Unprotected concurrent access to shared variable — classic data race"
}
```""",

    ("tsan", BugType.ATOMICITY_VIOLATION): """\
## Example: Atomicity Violation Detection
Source (simplified):
```c
int balance = 100;
pthread_mutex_t lock;
void *withdraw(void *arg) {
    pthread_mutex_lock(&lock);
    int b = balance;
    pthread_mutex_unlock(&lock);
    // Bug: balance read and write are in separate critical sections
    pthread_mutex_lock(&lock);
    balance = b - 50;
    pthread_mutex_unlock(&lock);
}
```
Correct prediction:
```json
{
  "hints": [
    {"thread_id": "withdraw", "action": "delay", "line_number": 6, "delay_us": 500,
     "reasoning": "Delay between unlock and re-lock to let another thread modify balance"}
  ],
  "predicted_bug_type": "atomicity_violation",
  "confidence": 0.90,
  "overall_reasoning": "Balance is read and written in separate critical sections — another thread can change it between the two"
}
```""",

    ("controlled", BugType.DEADLOCK): """\
## Example: Deadlock Detection
Source (simplified):
```c
pthread_mutex_t a, b;
void *t1(void *arg) { pthread_mutex_lock(&a); pthread_mutex_lock(&b); ... }
void *t2(void *arg) { pthread_mutex_lock(&b); pthread_mutex_lock(&a); ... }
```
Correct prediction:
```json
{
  "steps": [
    {"thread_id": 0, "operation": "create", "reasoning": "Main creates thread 1"},
    {"thread_id": 0, "operation": "create", "reasoning": "Main creates thread 2"},
    {"thread_id": 1, "operation": "lock", "reasoning": "T1 acquires lock A"},
    {"thread_id": 2, "operation": "lock", "reasoning": "T2 acquires lock B"},
    {"thread_id": 1, "operation": "lock", "reasoning": "T1 tries lock B — blocked by T2"},
    {"thread_id": 2, "operation": "lock", "reasoning": "T2 tries lock A — blocked by T1 = deadlock"}
  ],
  "predicted_bug_type": "deadlock",
  "confidence": 0.95,
  "overall_reasoning": "ABBA lock ordering: T1 holds A, waits B; T2 holds B, waits A",
  "fallback": "fifo"
}
```""",

    ("controlled", BugType.ORDER_VIOLATION): """\
## Example: Order Violation Detection
Source (simplified):
```c
int *ptr = NULL;
void *init(void *arg) { ptr = malloc(sizeof(int)); *ptr = 42; }
void *use(void *arg) { printf("%d", *ptr); }  // assumes init runs first
```
Correct prediction:
```json
{
  "steps": [
    {"thread_id": 0, "operation": "create", "reasoning": "Main creates init thread"},
    {"thread_id": 0, "operation": "create", "reasoning": "Main creates use thread"},
    {"thread_id": 2, "operation": "any", "reasoning": "Let use thread run BEFORE init — triggers NULL deref"}
  ],
  "predicted_bug_type": "order_violation",
  "confidence": 0.85,
  "overall_reasoning": "No synchronization enforcing init before use — if use runs first, ptr is NULL",
  "fallback": "fifo"
}
```""",

    ("genmc", BugType.WEAK_MEMORY): """\
## Example: Weak Memory Ordering Bug
Source (simplified):
```c
atomic_int flag = 0, data = 0;
// Thread 1: data = 42; flag = 1;  (both seq_cst)
// Thread 2: while(!flag); use(data);
```
Correct prediction:
```json
{
  "atomic_suggestions": [
    {"variable": "flag store", "line_number": 5, "current_ordering": "seq_cst",
     "suggested_ordering": "relaxed",
     "reasoning": "Weakening flag store to relaxed breaks message-passing guarantee"}
  ],
  "litmus_assertions": [
    {"condition": "data == 0 && flag == 1", "description": "Stale data with flag set",
     "expected_reachable": true}
  ],
  "memory_model": "rc11",
  "predicted_bug_type": "weak_memory",
  "confidence": 0.90,
  "overall_reasoning": "Relaxing the flag store breaks release/acquire pairing — data write may not be visible"
}
```""",

    ("probabilistic", BugType.DATA_RACE): """\
## Example: Probabilistic Data Race Detection
Source (simplified):
```c
int counter = 0;
void *inc(void *arg) { for(int i=0; i<1000; i++) counter++; }
// main: create 2 threads running inc, join both
```
Correct prediction:
```json
{
  "scheduler_distributions": [
    {"sync_point": "mutex_lock at loop body", "line_number": 3,
     "thread_weights": [
       {"thread_id": "inc", "probability": 0.7, "reasoning": "Interleaving increments is the race trigger"},
       {"thread_id": "main", "probability": 0.3, "reasoning": "Main is less likely to expose race"}
     ]}
  ],
  "delay_distributions": [
    {"thread_id": "inc", "line_number": 3, "prob_inject": 0.8,
     "mean_us": 100, "std_us": 50, "reasoning": "Delay inside loop to widen race window"}
  ],
  "overall_reasoning": "Unprotected concurrent increment — classic lost-update race",
  "confidence": 0.90,
  "detection_mode": "tsan"
}
```""",
}

# Generic examples when no specific bug type hint is available
_GENERIC_EXAMPLES: dict[str, list[BugType]] = {
    "tsan": [BugType.DATA_RACE],
    "controlled": [BugType.DEADLOCK],
    "genmc": [BugType.WEAK_MEMORY],
    "nidhugg": [BugType.WEAK_MEMORY],
    "probabilistic": [BugType.DATA_RACE],
}


def get_few_shot_examples(
    pass_name: str,
    bug_type: BugType | None = None,
    max_examples: int = 1,
) -> str:
    """Return formatted few-shot examples for a pass.

    Args:
        pass_name: The pass requesting examples (e.g., "tsan", "controlled").
        bug_type: Optional bug type hint from triage. If provided, selects
                  the most relevant example. If None, uses generic defaults.
        max_examples: Maximum number of examples to include.

    Returns:
        Formatted string to append to the prompt, or empty string if no examples.
    """
    examples: list[str] = []

    # Try exact match first
    if bug_type and bug_type != BugType.UNKNOWN:
        key = (pass_name, bug_type)
        if key in _EXAMPLES:
            examples.append(_EXAMPLES[key])

    # Fall back to generic examples for this pass
    if not examples:
        generic_types = _GENERIC_EXAMPLES.get(pass_name, [])
        for bt in generic_types:
            key = (pass_name, bt)
            if key in _EXAMPLES and len(examples) < max_examples:
                examples.append(_EXAMPLES[key])

    if not examples:
        return ""

    return "\n\n".join(examples[:max_examples])
