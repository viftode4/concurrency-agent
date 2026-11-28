import { useState } from 'react'
import { BookOpen, ChevronDown, ChevronRight } from 'lucide-react'

interface BugExplanation {
  title: string
  what: string
  example: string
}

const BUG_EXPLANATIONS: Record<string, BugExplanation> = {
  data_race: {
    title: 'Data Race',
    what: 'Two or more threads access the same memory location concurrently, and at least one is a write, without proper synchronization. The program\'s behavior depends on which thread runs first — making it non-deterministic.',
    example: 'Thread A reads a counter, Thread B increments it simultaneously. Without a lock, Thread A may read a partially-updated value, or both threads may overwrite each other\'s writes.',
  },
  atomicity_violation: {
    title: 'Atomicity Violation',
    what: 'A sequence of operations that should execute atomically (without interruption) gets interleaved with operations from another thread. The "check-then-act" pattern is the classic example.',
    example: 'Thread A checks if a pointer is non-null, then dereferences it. Between the check and the dereference, Thread B sets the pointer to null — Thread A crashes.',
  },
  order_violation: {
    title: 'Order Violation',
    what: 'Thread A assumes Thread B has already completed some operation (like initialization), but Thread B hasn\'t run yet. The threads execute in an unexpected order.',
    example: 'A consumer thread reads from a buffer before the producer has written to it, because no synchronization enforces the producer-first ordering.',
  },
  deadlock: {
    title: 'Deadlock',
    what: 'Two or more threads each hold a resource the other needs, and neither can proceed. The classic pattern is acquiring multiple locks in different orders across threads (ABBA deadlock).',
    example: 'Thread 1 locks mutex A then waits for mutex B. Thread 2 locks mutex B then waits for mutex A. Neither can make progress — the program hangs forever.',
  },
  weak_memory: {
    title: 'Weak Memory Ordering',
    what: 'On modern CPUs, memory operations can be reordered for performance. Code that looks correct under sequential consistency can fail when the CPU or compiler reorders stores and loads.',
    example: 'Thread A stores data then sets a flag. Thread B sees the flag but reads stale data — because the CPU reordered Thread A\'s store, the flag became visible before the data.',
  },
}

interface BugExplanationPanelProps {
  bugType: string
}

export function BugExplanationPanel({ bugType }: BugExplanationPanelProps) {
  const [expanded, setExpanded] = useState(false)
  const explanation = BUG_EXPLANATIONS[bugType]
  if (!explanation) return null

  return (
    <div className="mt-2">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1.5 text-[10px] text-accent font-semibold cursor-pointer hover:text-accent/80 transition-colors"
      >
        <BookOpen className="w-3 h-3" />
        {expanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
        What is a {explanation.title}?
      </button>
      {expanded && (
        <div className="mt-1.5 bg-surface rounded p-2.5 space-y-2 text-[11px] leading-relaxed">
          <p className="text-text-primary">{explanation.what}</p>
          <p className="text-text-dim">
            <span className="font-semibold text-text-primary">Example: </span>
            {explanation.example}
          </p>
        </div>
      )}
    </div>
  )
}
