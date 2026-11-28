"""Probabilistic sampler: draws concrete (schedule, hints) pairs from LLM distributions.

The sampler is intentionally kept as a pure function module with no side effects.
This makes it easy to replace sample_n with an importance sampler in the future
without touching any other component.
"""

from __future__ import annotations

import numpy as np

from .schemas import (
    DeterministicSchedule,
    HintAction,
    ProbabilisticPrediction,
    ScheduleHint,
    ScheduleStep,
)


_MAIN_NAMES: frozenset[str] = frozenset(
    {"main", "t0", "thread0", "thread_main", "main_thread"}
)


def _thread_name_to_id(name: str, all_names: list[str]) -> int:
    """Map a thread function name to a controlled-scheduler thread ID.

    The controlled scheduler numbers threads by creation order:
      0 = main thread
      1 = first pthread_create / goroutine
      2 = second pthread_create / goroutine
      ...

    If 'main' (or equivalent) appears explicitly in all_names, it gets ID 0
    and workers are numbered 1, 2, ... in their order among non-main names.
    If main is absent, all listed threads are workers starting at ID 1.
    """
    if name.lower() in _MAIN_NAMES:
        return 0
    non_main = [n for n in all_names if n.lower() not in _MAIN_NAMES]
    worker_idx = non_main.index(name)
    return worker_idx + 1


def sample_once(
    prediction: ProbabilisticPrediction,
    seed: int,
) -> tuple[DeterministicSchedule, list[ScheduleHint]]:
    """Draw one concrete (schedule, hints) pair by sampling from the distributions.

    Args:
        prediction: LLM-produced probability distributions.
        seed: Random seed for reproducibility. Use a different seed per sample.

    Returns:
        A (DeterministicSchedule, list[ScheduleHint]) pair compatible with runner.run_controlled().
    """
    rng = np.random.default_rng(seed)

    # --- Sample schedule ---
    # For each sync point, pick one thread by its probability weight.
    # ScheduleStep.thread_id uses controlled-scheduler numbering: 0=main, 1=first worker, ...
    steps: list[ScheduleStep] = []
    for dist in prediction.scheduler_distributions:
        if not dist.thread_weights:
            continue

        threads = [w.thread_id for w in dist.thread_weights]
        probs = np.array([w.probability for w in dist.thread_weights], dtype=float)

        # Normalize in case LLM probabilities don't sum exactly to 1.0
        total = probs.sum()
        if total > 0:
            probs = probs / total
        else:
            probs = np.ones(len(probs)) / len(probs)

        chosen_name = rng.choice(threads, p=probs)
        thread_id = _thread_name_to_id(chosen_name, threads)
        chosen_idx = threads.index(chosen_name)
        steps.append(
            ScheduleStep(
                thread_id=thread_id,
                operation="any",
                reasoning=f"sampled {chosen_name} (thread {thread_id}) prob={probs[chosen_idx]:.2f}",
            )
        )

    schedule = DeterministicSchedule(steps=steps, fallback="fifo")

    # --- Sample delays ---
    hints: list[ScheduleHint] = []
    for d in prediction.delay_distributions:
        if rng.random() < d.prob_inject:
            raw_delay = rng.normal(d.mean_us, d.std_us)
            # Cap at 100µs so instrumented tight loops (e.g. 100k iterations) don't timeout.
            delay_us = int(max(1.0, min(100.0, raw_delay)))
            hints.append(
                ScheduleHint(
                    thread_id=d.thread_id,
                    action=HintAction.DELAY,
                    line_number=d.line_number,
                    delay_us=delay_us,
                    reasoning="sampled from probabilistic prediction",
                )
            )

    return schedule, hints


def sample_n(
    prediction: ProbabilisticPrediction,
    n: int,
    base_seed: int = 42,
) -> list[tuple[DeterministicSchedule, list[ScheduleHint]]]:
    """Draw n independent samples from the prediction distributions.

    Each sample uses seed = base_seed + i, ensuring reproducibility
    while keeping samples independent.

    Args:
        prediction: LLM-produced probability distributions.
        n: Number of samples to draw.
        base_seed: Base random seed. Sample i uses seed base_seed + i.

    Returns:
        List of n (schedule, hints) pairs.
    """
    return [sample_once(prediction, seed=base_seed + i) for i in range(n)]


def reweight_prediction(
    prediction: ProbabilisticPrediction,
    previous_results: list[tuple[object, bool]],
    boost_factor: float = 2.0,
    decay_factor: float = 0.8,
) -> ProbabilisticPrediction:
    """Return a new prediction with thread weights shifted toward bug-finding orderings.

    Uses multiplicative weight update:
    - Bug-finding runs: boost the probabilities that were used (2x)
    - Non-bug runs: slightly decay those probabilities (0.8x)
    - Renormalize after all updates.

    Args:
        prediction: Original LLM prediction with probability distributions.
        previous_results: List of (schedule_or_None, found_bug) tuples.
        boost_factor: Multiplier for bug-finding threads (default 2.0).
        decay_factor: Multiplier for non-bug threads (default 0.8).

    Returns:
        New ProbabilisticPrediction with updated weights (immutable).
    """
    if not previous_results:
        return prediction

    # Count bug vs no-bug outcomes
    n_bugs = sum(1 for _, found in previous_results if found)
    n_clean = len(previous_results) - n_bugs

    if n_bugs == 0 and n_clean == 0:
        return prediction

    # Build updated scheduler distributions
    new_dists = []
    for dist in prediction.scheduler_distributions:
        if not dist.thread_weights:
            new_dists.append(dist)
            continue

        # Apply multiplicative update to thread weights
        new_weights = []
        for w in dist.thread_weights:
            # If bugs were found, boost higher-probability threads
            # If no bugs, slightly reduce dominant thread to explore alternatives
            if n_bugs > 0:
                multiplier = boost_factor if w.probability > 0.5 else 1.0
            else:
                # No bugs found: explore more by boosting low-probability threads
                multiplier = 1.0 / decay_factor if w.probability < 0.3 else decay_factor
            new_prob = max(0.01, w.probability * multiplier)
            new_weights.append(w.model_copy(update={"probability": new_prob}))

        # Renormalize
        total = sum(w.probability for w in new_weights)
        if total > 0:
            new_weights = [
                w.model_copy(update={"probability": w.probability / total})
                for w in new_weights
            ]

        new_dists.append(dist.model_copy(update={"thread_weights": new_weights}))

    return prediction.model_copy(update={"scheduler_distributions": new_dists})


def importance_sample_n(
    prediction: ProbabilisticPrediction,
    n: int,
    base_seed: int = 42,
    previous_results: list[tuple[object, bool]] | None = None,
) -> list[tuple[DeterministicSchedule, list[ScheduleHint]]]:
    """Draw n samples with importance weighting from previous results.

    Round 1 should use sample_n() (no history). Round 2+ uses this function
    which shifts probability mass toward bug-finding thread orderings.

    Args:
        prediction: LLM-produced probability distributions.
        n: Number of samples to draw.
        base_seed: Base random seed.
        previous_results: List of (schedule_or_None, found_bug) from prior rounds.

    Returns:
        List of n (schedule, hints) pairs.
    """
    if not previous_results:
        return sample_n(prediction, n, base_seed)

    reweighted = reweight_prediction(prediction, previous_results)
    return [sample_once(reweighted, seed=base_seed + i) for i in range(n)]
