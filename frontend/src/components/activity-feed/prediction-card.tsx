import { Sparkles, Bug, Target, Layers, Footprints } from 'lucide-react'
import type { WsPrediction } from '@/types/ws'

interface PredictionCardProps {
  msg: WsPrediction
}

const TYPE_LABELS: Record<string, { label: string; color: string }> = {
  data_race: { label: 'Data Race', color: 'bg-red-400/20 text-red-400' },
  atomicity_violation: { label: 'Atomicity Violation', color: 'bg-orange-400/20 text-orange-400' },
  order_violation: { label: 'Order Violation', color: 'bg-yellow-400/20 text-yellow-400' },
  deadlock: { label: 'Deadlock', color: 'bg-purple-400/20 text-purple-400' },
  weak_memory: { label: 'Weak Memory', color: 'bg-blue-400/20 text-blue-400' },
  assertion_violation: { label: 'Assertion Violation', color: 'bg-pink-400/20 text-pink-400' },
  unknown: { label: 'Unknown', color: 'bg-white/10 text-text-dim' },
}

export function PredictionCard({ msg }: PredictionCardProps) {
  const typeInfo = TYPE_LABELS[msg.bug_type] ?? TYPE_LABELS['unknown']

  return (
    <div className="bg-bg border border-border rounded-lg p-3 mb-2">
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-2">
        <Sparkles className="w-3.5 h-3.5 text-warning shrink-0" />
        LLM Prediction
      </div>

      <div className="flex flex-wrap gap-1.5 mb-2">
        {/* Bug type — prominent */}
        <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold ${typeInfo.color}`}>
          <Bug className="w-3 h-3" />
          {typeInfo.label}
        </span>

        {/* Confidence */}
        <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold ${
          msg.confidence >= 70
            ? 'bg-success/20 text-success'
            : msg.confidence >= 40
              ? 'bg-warning/20 text-warning'
              : 'bg-danger/20 text-danger'
        }`}>
          <Target className="w-3 h-3" />
          {msg.confidence}% confidence
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {msg.hints > 0 && (
          <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono text-text-dim bg-white/5">
            <Layers className="w-3 h-3" />
            {msg.hints} delay hints
          </span>
        )}
        {msg.steps > 0 && (
          <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono text-text-dim bg-white/5">
            <Footprints className="w-3 h-3" />
            {msg.steps} schedule steps
          </span>
        )}
      </div>

      {/* Confidence bar */}
      <div className="w-full h-1.5 bg-border rounded-full mt-2">
        <div
          className={`h-full rounded-full transition-all ${
            msg.confidence >= 70
              ? 'bg-success'
              : msg.confidence >= 40
                ? 'bg-warning'
                : 'bg-danger'
          }`}
          style={{ width: `${msg.confidence}%` }}
        />
      </div>
    </div>
  )
}
