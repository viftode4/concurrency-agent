import { ArrowRight } from 'lucide-react'
import type { WsStep } from '@/types/ws'

interface StepCardProps {
  msg: WsStep
}

export function StepCard({ msg }: StepCardProps) {
  return (
    <div
      className="bg-bg border border-border rounded-lg p-3 mb-2"
      style={{ borderLeft: '3px solid var(--color-purple)' }}
    >
      <div className="font-mono text-[11px] space-y-1">
        <div className="flex items-center gap-1">
          <ArrowRight className="w-3 h-3 text-purple shrink-0" />
          <span className="text-purple font-semibold">T{msg.thread_id}</span>
          <span className="text-text-dim"> ({msg.operation})</span>
        </div>
        <div className="text-text-dim leading-snug">{msg.reasoning}</div>
      </div>
    </div>
  )
}
