import { useState } from 'react'
import { ChevronRight, CheckCircle2, XCircle } from 'lucide-react'
import type { RoundGroup } from '@/lib/run-detail-helpers'

interface RoundAccordionItemProps {
  round: RoundGroup
  defaultOpen?: boolean
}

export function RoundAccordionItem({ round, defaultOpen = false }: RoundAccordionItemProps) {
  const [open, setOpen] = useState(defaultOpen)
  const hasBug = round.bugFound !== null

  return (
    <div className="border border-border rounded-lg overflow-hidden">
      {/* Header */}
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="w-full flex items-center gap-3 px-3 py-2 text-left hover:bg-surface/50 transition-colors"
      >
        <ChevronRight
          className={`w-3.5 h-3.5 text-text-dim transition-transform ${open ? 'rotate-90' : ''}`}
        />
        <span className="inline-flex items-center justify-center w-6 h-6 rounded bg-accent/20 text-accent text-xs font-bold">
          {round.round}
        </span>
        <span className="text-xs text-text-dim font-mono">{round.strategy}</span>
        <span className="ml-auto">
          {hasBug ? (
            <CheckCircle2 className="w-4 h-4 text-success" />
          ) : (
            <XCircle className="w-4 h-4 text-danger" />
          )}
        </span>
      </button>

      {/* Body */}
      {open && (
        <div className="px-3 pb-3 space-y-4 border-t border-border">
          {/* LLM Prediction */}
          {round.prediction && (
            <div className="pt-3 space-y-1">
              <h4 className="text-xs font-semibold text-text-dim uppercase tracking-wide">
                LLM Prediction
              </h4>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="px-2 py-0.5 rounded bg-purple/20 text-purple text-[11px] font-mono">
                  {round.prediction.bug_type}
                </span>
                <span className="text-[11px] text-text-dim">
                  Confidence: {Math.round(round.prediction.confidence * 100)}%
                </span>
              </div>
              {round.prediction.data && (
                <p className="text-[11px] text-text-secondary leading-relaxed">
                  {round.prediction.data}
                </p>
              )}
            </div>
          )}

          {/* Hints table */}
          {round.hints.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-text-dim uppercase tracking-wide">
                Hints
              </h4>
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] font-mono">
                  <thead>
                    <tr className="text-text-dim text-left border-b border-border">
                      <th className="py-1 pr-3">Line</th>
                      <th className="py-1 pr-3">Thread</th>
                      <th className="py-1 pr-3">Action</th>
                      <th className="py-1 pr-3">Reasoning</th>
                    </tr>
                  </thead>
                  <tbody>
                    {round.hints.map((hint, i) => (
                      <tr key={i} className="border-b border-border/50">
                        <td className="py-1 pr-3 text-accent">{hint.line}</td>
                        <td className="py-1 pr-3">{hint.thread}</td>
                        <td className="py-1 pr-3">{hint.action}</td>
                        <td className="py-1 pr-3 text-text-secondary">{hint.reasoning}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Steps table */}
          {round.steps.length > 0 && (
            <div className="space-y-1">
              <h4 className="text-xs font-semibold text-text-dim uppercase tracking-wide">
                Steps
              </h4>
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] font-mono">
                  <thead>
                    <tr className="text-text-dim text-left border-b border-border">
                      <th className="py-1 pr-3">Step#</th>
                      <th className="py-1 pr-3">Thread_id</th>
                      <th className="py-1 pr-3">Operation</th>
                      <th className="py-1 pr-3">Reasoning</th>
                    </tr>
                  </thead>
                  <tbody>
                    {round.steps.map((step, i) => (
                      <tr key={i} className="border-b border-border/50">
                        <td className="py-1 pr-3 text-accent">{i + 1}</td>
                        <td className="py-1 pr-3">{step.thread_id}</td>
                        <td className="py-1 pr-3">{step.operation}</td>
                        <td className="py-1 pr-3 text-text-secondary">{step.reasoning}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Result */}
          <div className="space-y-1">
            <h4 className="text-xs font-semibold text-text-dim uppercase tracking-wide">
              Result
            </h4>
            {hasBug ? (
              <div className="flex items-start gap-2">
                <CheckCircle2 className="w-3.5 h-3.5 text-success mt-0.5 shrink-0" />
                <div className="space-y-0.5">
                  <span className="text-[11px] text-success font-semibold">Bug found</span>
                  {round.bugFound!.level && (
                    <span className="ml-2 px-1.5 py-0.5 rounded bg-danger/20 text-danger text-[11px] font-mono">
                      {round.bugFound!.level}
                    </span>
                  )}
                  {round.bugFound!.data && (
                    <pre className="text-[11px] text-text-secondary whitespace-pre-wrap mt-1 leading-relaxed">
                      {round.bugFound!.data}
                    </pre>
                  )}
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <XCircle className="w-3.5 h-3.5 text-text-dim shrink-0" />
                <span className="text-[11px] text-text-dim">No bug detected this round</span>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
