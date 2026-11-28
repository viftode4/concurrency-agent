import { useMemo } from 'react'
import type { WsMessage } from '@/types/ws'
import { extractRoundGroups } from '@/lib/run-detail-helpers'
import { getStrategyInfo } from '@/lib/strategy-labels'
import { RoundAccordionItem } from './round-accordion-item'

interface RoundTimelineProps {
  messages: WsMessage[]
}

export function RoundTimeline({ messages }: RoundTimelineProps) {
  const roundGroups = useMemo(() => extractRoundGroups(messages), [messages])

  if (roundGroups.length === 0) {
    return (
      <div>
        <h2 className="text-sm font-semibold text-text-primary mb-3">Round Timeline</h2>
        <p className="text-xs text-text-dim">No round data available yet.</p>
      </div>
    )
  }

  const firstBugIndex = roundGroups.findIndex((r) => r.bugFound !== null)

  let lastStrategy = ''

  return (
    <div>
      <h2 className="text-sm font-semibold text-text-primary mb-3">Round Timeline</h2>
      <div className="space-y-2">
        {roundGroups.map((round, idx) => {
          const showStrategyHeader = round.strategy !== lastStrategy
          lastStrategy = round.strategy
          const info = getStrategyInfo(round.strategy)
          const hasBug = round.bugFound !== null
          const borderColor = hasBug ? 'border-l-success' : 'border-l-border'

          return (
            <div key={`${round.strategy}-${round.round}`}>
              {showStrategyHeader && (
                <div className="flex items-center gap-2 mt-3 mb-2 first:mt-0">
                  <span className="text-xs font-semibold text-text-primary">{info.label}</span>
                  {info.desc && (
                    <span className="text-[10px] text-text-dim">{info.desc}</span>
                  )}
                </div>
              )}
              <div className={`border-l-2 ${borderColor} pl-3`}>
                <RoundAccordionItem round={round} defaultOpen={idx === firstBugIndex} />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
