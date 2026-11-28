import { useState } from 'react'
import { Brain, Target, ChevronDown, ChevronRight, Crosshair, Timer } from 'lucide-react'
import type { WsProbPrediction } from '@/types/ws'

interface ProbPredictionCardProps {
  msg: WsProbPrediction
  onHighlight: (line: number, cls: string, annotation: string) => void
}

const MODE_LABELS: Record<string, { label: string; color: string }> = {
  tsan: { label: 'TSan', color: 'bg-red-400/20 text-red-400' },
  controlled: { label: 'Controlled', color: 'bg-purple-400/20 text-purple-400' },
  both: { label: 'Both', color: 'bg-blue-400/20 text-blue-400' },
}

const THREAD_COLORS = [
  'bg-blue-400', 'bg-orange-400', 'bg-green-400', 'bg-pink-400',
  'bg-yellow-400', 'bg-cyan-400', 'bg-red-400', 'bg-violet-400',
]

export function ProbPredictionCard({ msg, onHighlight }: ProbPredictionCardProps) {
  const [expanded, setExpanded] = useState(false)
  const [expandedDelays, setExpandedDelays] = useState(false)
  const conf = Math.round(msg.confidence * 100)
  const modeInfo = MODE_LABELS[msg.detection_mode] ?? MODE_LABELS['both']

  return (
    <div className="bg-bg border border-border rounded-lg p-3 mb-2">
      {/* Header */}
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-2">
        <Brain className="w-3.5 h-3.5 text-blue-400 shrink-0" />
        Probabilistic Prediction
      </div>

      {/* Badges */}
      <div className="flex flex-wrap gap-1.5 mb-2">
        <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold ${
          conf >= 70 ? 'bg-success/20 text-success' : conf >= 40 ? 'bg-warning/20 text-warning' : 'bg-danger/20 text-danger'
        }`}>
          <Target className="w-3 h-3" />
          {conf}% confidence
        </span>
        <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold ${modeInfo.color}`}>
          {modeInfo.label}
        </span>
        <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono text-text-dim bg-white/5">
          <Crosshair className="w-3 h-3" />
          {msg.scheduler_distributions.length} sync points
        </span>
        <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full font-mono text-text-dim bg-white/5">
          <Timer className="w-3 h-3" />
          {msg.delay_distributions.length} delay sites
        </span>
      </div>

      {/* Confidence bar */}
      <div className="w-full h-1.5 bg-border rounded-full mb-3">
        <div
          className={`h-full rounded-full transition-all ${
            conf >= 70 ? 'bg-success' : conf >= 40 ? 'bg-warning' : 'bg-danger'
          }`}
          style={{ width: `${conf}%` }}
        />
      </div>

      {/* Overall reasoning */}
      {msg.overall_reasoning && (
        <div className="text-[11px] text-text-dim bg-surface rounded p-2 mb-3 leading-relaxed">
          {msg.overall_reasoning}
        </div>
      )}

      {/* Scheduler distributions */}
      {msg.scheduler_distributions.length > 0 && (
        <div className="mb-3">
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-1.5 cursor-pointer hover:text-text-primary transition-colors"
          >
            {expanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            Thread Distributions ({msg.scheduler_distributions.length})
          </button>
          {expanded && (
            <div className="space-y-2">
              {msg.scheduler_distributions.map((dist, i) => (
                <div key={i} className="bg-surface rounded p-2">
                  <button
                    onClick={() => onHighlight(dist.line_number, 'hl-prob', dist.sync_point)}
                    className="text-[11px] text-accent font-mono mb-1.5 cursor-pointer hover:underline block"
                  >
                    L{dist.line_number}: {dist.sync_point}
                  </button>
                  {/* Probability bar */}
                  <div className="flex h-5 rounded overflow-hidden mb-1">
                    {dist.thread_weights.map((w, j) => (
                      <div
                        key={j}
                        className={`${THREAD_COLORS[j % THREAD_COLORS.length]} flex items-center justify-center transition-all`}
                        style={{ width: `${Math.max(w.probability * 100, 8)}%` }}
                        title={`${w.thread_id}: ${(w.probability * 100).toFixed(0)}% — ${w.reasoning}`}
                      >
                        <span className="text-[9px] font-bold text-black truncate px-1">
                          {w.thread_id} {(w.probability * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                  {/* Thread legend */}
                  <div className="flex flex-wrap gap-x-3 gap-y-0.5">
                    {dist.thread_weights.map((w, j) => (
                      <span key={j} className="text-[9px] text-text-dim" title={w.reasoning}>
                        <span className={`inline-block w-1.5 h-1.5 rounded-full ${THREAD_COLORS[j % THREAD_COLORS.length]} mr-0.5`} />
                        {w.thread_id}: {(w.probability * 100).toFixed(0)}%
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Delay distributions */}
      {msg.delay_distributions.length > 0 && (
        <div>
          <button
            onClick={() => setExpandedDelays(!expandedDelays)}
            className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-1.5 cursor-pointer hover:text-text-primary transition-colors"
          >
            {expandedDelays ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            Delay Injections ({msg.delay_distributions.length})
          </button>
          {expandedDelays && (
            <div className="space-y-1">
              {msg.delay_distributions.map((d, i) => (
                <div key={i} className="flex items-center gap-2 bg-surface rounded px-2 py-1.5">
                  <button
                    onClick={() => onHighlight(d.line_number, 'hl-prob', `delay p=${(d.prob_inject * 100).toFixed(0)}%`)}
                    className="text-[11px] text-accent font-mono cursor-pointer hover:underline shrink-0"
                  >
                    L{d.line_number}
                  </button>
                  <span className="text-[10px] text-text-dim font-mono">{d.thread_id}</span>
                  <span className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-semibold ${
                    d.prob_inject >= 0.7 ? 'bg-success/20 text-success' : d.prob_inject >= 0.3 ? 'bg-warning/20 text-warning' : 'bg-white/10 text-text-dim'
                  }`}>
                    {(d.prob_inject * 100).toFixed(0)}%
                  </span>
                  <span className="text-[10px] text-text-dim font-mono">
                    {d.mean_us.toFixed(0)}&plusmn;{d.std_us.toFixed(0)}&micro;s
                  </span>
                  {d.reasoning && (
                    <span className="text-[9px] text-text-dim truncate ml-auto" title={d.reasoning}>
                      {d.reasoning}
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
