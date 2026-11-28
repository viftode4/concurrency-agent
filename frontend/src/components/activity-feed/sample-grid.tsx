import type { WsProbSampleResult } from '@/types/ws'

interface SampleDotProps {
  msg: WsProbSampleResult
}

export function SampleDot({ msg }: SampleDotProps) {
  return (
    <span
      className={`inline-block w-2.5 h-2.5 rounded-full mx-0.5 my-0.5 transition-all ${
        msg.found_bug ? 'bg-danger shadow-[0_0_4px_rgba(248,81,73,0.5)]' : 'bg-success/40'
      }`}
      title={`Sample ${msg.sample_index}: ${msg.found_bug ? `BUG (${msg.bug_type ?? 'unknown'})` : 'clean'}${
        msg.sanitizer_output ? ` — ${msg.sanitizer_output.slice(0, 100)}` : ''
      }`}
    />
  )
}

interface SampleGridProps {
  samples: WsProbSampleResult[]
  totalExpected?: number
}

export function SampleGrid({ samples, totalExpected }: SampleGridProps) {
  const bugsFound = samples.filter((s) => s.found_bug).length
  const total = samples.length
  const pct = total > 0 ? ((bugsFound / total) * 100).toFixed(0) : '0'

  return (
    <div className="bg-bg border border-border rounded-lg p-2 mb-2">
      <div className="flex flex-wrap items-center gap-0.5 mb-1.5">
        {samples.map((s) => (
          <SampleDot key={s.sample_index} msg={s} />
        ))}
        {/* Show placeholder dots for remaining expected samples */}
        {totalExpected && total < totalExpected && Array.from({ length: totalExpected - total }, (_, i) => (
          <span
            key={`pending-${i}`}
            className="inline-block w-2.5 h-2.5 rounded-full mx-0.5 my-0.5 bg-border animate-pulse"
          />
        ))}
      </div>
      <div className="text-[10px] text-text-dim font-mono">
        {bugsFound > 0 ? (
          <span className="text-danger font-semibold">{bugsFound}/{total} samples triggered a bug ({pct}%)</span>
        ) : (
          <span>{total} samples — no bugs found</span>
        )}
      </div>
    </div>
  )
}
