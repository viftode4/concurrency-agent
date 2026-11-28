import { useAppStore } from '@/stores/app-store'
import type { PipelineStep } from '@/types/state'
import { Check } from 'lucide-react'

const STEPS = ['Init', 'LLM Request', 'Execution', 'Result'] as const
const STEP_KEYS: PipelineStep[] = ['init', 'llm', 'execution', 'result']

function stepIndex(step: PipelineStep): number {
  const idx = STEP_KEYS.indexOf(step)
  return idx === -1 ? -1 : idx
}


export function ProgressStepper() {
  const activeRun = useAppStore((s) => s.activeRun)

  if (!activeRun || activeRun.step === 'idle') return null

  const currentIdx = stepIndex(activeRun.step)
  const { currentRound, totalRounds } = activeRun
  const roundLabel = totalRounds > 0 ? `Round ${currentRound}/${totalRounds}` : null

  return (
    <div role="list" className="flex items-center gap-0 px-4 py-2 bg-surface/50 border-b border-border">
      {roundLabel && (
        <span className="text-[10px] font-mono text-accent mr-3 whitespace-nowrap">
          {roundLabel}
        </span>
      )}
      {STEPS.map((label, i) => {
        const isCompleted = i < currentIdx
        const isActive = i === currentIdx
        const isFuture = i > currentIdx

        return (
          <div key={label} role="listitem" aria-current={isActive ? 'step' : undefined} className="flex items-center flex-1 last:flex-none">
            <div className="flex items-center gap-1.5">
              {/* Circle */}
              {isCompleted && (
                <div className="w-5 h-5 rounded-full flex items-center justify-center bg-success text-black text-[10px] font-bold">
                  <Check className="w-2.5 h-2.5" />
                </div>
              )}
              {isActive && (
                <div className="w-5 h-5 rounded-full flex items-center justify-center bg-accent text-black text-[10px] font-bold animate-pulse-slow">
                  {i + 1}
                </div>
              )}
              {isFuture && (
                <div className="w-5 h-5 rounded-full flex items-center justify-center border border-border text-text-dim text-[10px] font-bold">
                  {i + 1}
                </div>
              )}

              {/* Label */}
              <span
                className={`text-[11px] font-medium whitespace-nowrap ${
                  isCompleted
                    ? 'text-success'
                    : isActive
                      ? 'text-accent'
                      : 'text-text-dim'
                }`}
              >
                {label}
              </span>
            </div>

            {/* Connecting line */}
            {i < STEPS.length - 1 && (
              <div
                className={`h-px flex-1 mx-2 ${
                  isCompleted ? 'bg-success' : 'bg-border'
                }`}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
