import { BarChart3 } from 'lucide-react'
import type { WsProbRoundSummary } from '@/types/ws'

interface ProbRoundSummaryCardProps {
  msg: WsProbRoundSummary
}

export function ProbRoundSummaryCard({ msg }: ProbRoundSummaryCardProps) {
  const hitRate = msg.total_samples > 0 ? ((msg.bugs_this_round / msg.total_samples) * 100).toFixed(0) : '0'
  const hasBugs = msg.bugs_this_round > 0

  return (
    <div className={`border rounded-lg p-3 mb-2 ${
      hasBugs ? 'bg-danger/5 border-danger/30' : 'bg-surface border-border'
    }`}>
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-2">
        <BarChart3 className="w-3.5 h-3.5 shrink-0" />
        Round {msg.round}/{msg.total_rounds} Summary
      </div>

      <div className="grid grid-cols-3 gap-2">
        <div className="text-center">
          <div className={`text-lg font-bold font-mono ${hasBugs ? 'text-danger' : 'text-text-primary'}`}>
            {msg.bugs_this_round}/{msg.total_samples}
          </div>
          <div className="text-[9px] text-text-dim uppercase">bugs this round</div>
        </div>
        <div className="text-center">
          <div className={`text-lg font-bold font-mono ${hasBugs ? 'text-danger' : 'text-text-dim'}`}>
            {hitRate}%
          </div>
          <div className="text-[9px] text-text-dim uppercase">hit rate</div>
        </div>
        <div className="text-center">
          <div className="text-lg font-bold font-mono text-text-primary">
            {msg.total_bugs_so_far}
          </div>
          <div className="text-[9px] text-text-dim uppercase">total bugs</div>
        </div>
      </div>

      {/* Progress bar for rounds */}
      <div className="mt-2 flex gap-1">
        {Array.from({ length: msg.total_rounds }, (_, i) => (
          <div
            key={i}
            className={`h-1 flex-1 rounded-full ${
              i < msg.round
                ? (hasBugs ? 'bg-danger' : 'bg-success/50')
                : 'bg-border'
            }`}
          />
        ))}
      </div>
    </div>
  )
}
