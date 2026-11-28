import { MapPin, Timer, Shuffle } from 'lucide-react'
import type { WsHint } from '@/types/ws'

interface HintCardProps {
  msg: WsHint
  onClick: () => void
}

const ACTION_INFO: Record<string, { label: string; desc: string; Icon: typeof Timer }> = {
  delay: { label: 'Delay', desc: 'Insert a timed pause to widen the race window', Icon: Timer },
  yield: { label: 'Yield', desc: 'Force a context switch to expose interleaving', Icon: Shuffle },
}

export function HintCard({ msg, onClick }: HintCardProps) {
  const actionInfo = ACTION_INFO[msg.action] ?? { label: msg.action, desc: '', Icon: Timer }
  const { Icon } = actionInfo

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={onClick}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onClick?.() } }}
      className="bg-bg border border-border rounded-lg p-3 mb-2 cursor-pointer hover:bg-surface transition-colors"
      style={{ borderLeft: '3px solid var(--color-accent)' }}
    >
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-1.5">
        <MapPin className="w-3 h-3 text-accent shrink-0" />
        Schedule Hint
        <span className="text-[9px] font-normal normal-case ml-1">click to highlight in source</span>
      </div>
      <div className="font-mono text-[11px] space-y-1">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-accent/15 text-accent font-semibold">
            Line {msg.line}
          </span>
          <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-purple/15 text-purple font-semibold">
            {msg.thread}
          </span>
          <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-warning/15 text-warning">
            <Icon className="w-3 h-3" />
            {actionInfo.label}
          </span>
        </div>
        <div className="text-text-dim leading-snug text-[10px]">{msg.reasoning}</div>
      </div>
    </div>
  )
}
