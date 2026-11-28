import { useMemo } from 'react'
import { Clock, RotateCw, Cpu, TrendingUp } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { buildPlainEnglishSummary } from '@/lib/run-summary'
import { extractRoundGroups } from '@/lib/run-detail-helpers'
import { getStrategyInfo } from '@/lib/strategy-labels'

interface RunPlainSummaryProps {
  entry: SessionEntry
  messages: WsMessage[]
}

export function RunPlainSummary({ entry, messages }: RunPlainSummaryProps) {
  const summary = useMemo(() => buildPlainEnglishSummary(entry, messages), [entry, messages])
  const roundGroups = useMemo(() => extractRoundGroups(messages), [messages])

  const bugRound = roundGroups.find((r) => r.bugFound !== null)
  const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
  const strategyLabel = strategies.length > 0
    ? strategies.map((s) => getStrategyInfo(s).label).join(', ')
    : 'N/A'

  const confidence = bugRound?.prediction
    ? `${Math.round(bugRound.prediction.confidence * 100)}%`
    : 'N/A'

  const bugRoundDisplay = bugRound
    ? `${bugRound.round}/${bugRound.total}`
    : `${roundGroups.length}`

  return (
    <div className="space-y-3">
      <p className="text-sm text-text-secondary leading-relaxed">{summary}</p>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
        <MetricCard icon={Clock} label="Time" value={`${entry.elapsed.toFixed(1)}s`} />
        <MetricCard icon={RotateCw} label="Rounds" value={bugRoundDisplay} />
        <MetricCard icon={Cpu} label="Strategy" value={strategyLabel} />
        <MetricCard icon={TrendingUp} label="Confidence" value={confidence} />
      </div>
    </div>
  )
}

function MetricCard({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: string
}) {
  return (
    <div className="bg-surface border border-border rounded-lg px-3 py-2">
      <div className="flex items-center gap-1.5 mb-1">
        <Icon className="w-3 h-3 text-text-dim" />
        <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">{label}</span>
      </div>
      <span className="text-xs font-semibold text-text-primary truncate block">{value}</span>
    </div>
  )
}
