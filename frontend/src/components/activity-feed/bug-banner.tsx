import { AlertTriangle, Wrench, CheckCircle2, XCircle } from 'lucide-react'
import type { WsBugFound } from '@/types/ws'
import { BugExplanationPanel } from '@/components/activity-feed/bug-explanation'

interface BugBannerProps {
  msg: WsBugFound
  onRepair?: () => void
}

function parseBugInfo(data: string) {
  // Parse: "BUG FOUND! Type: deadlock (predicted: data_race, MISMATCH), 1/10 runs"
  const typeMatch = data.match(/Type:\s*(\w+)/)
  const predictedMatch = data.match(/predicted:\s*(\w+)/)
  const matchStatus = data.match(/(MATCH|MISMATCH)/)
  const runsMatch = data.match(/(\d+)\/(\d+)\s*runs/)

  return {
    detectedType: typeMatch?.[1] ?? null,
    predictedType: predictedMatch?.[1] ?? null,
    isMatch: matchStatus?.[1] === 'MATCH',
    hasMismatch: matchStatus?.[1] === 'MISMATCH',
    bugsInRuns: runsMatch ? `${runsMatch[1]}/${runsMatch[2]}` : null,
  }
}

const TYPE_LABELS: Record<string, string> = {
  data_race: 'Data Race',
  atomicity_violation: 'Atomicity Violation',
  order_violation: 'Order Violation',
  deadlock: 'Deadlock',
  weak_memory: 'Weak Memory',
  assertion_violation: 'Assertion Violation',
  uninitialized_read: 'Uninitialized Read',
  unknown: 'Unknown',
}

export function BugBanner({ msg, onRepair }: BugBannerProps) {
  const info = parseBugInfo(msg.data)

  return (
    <div className="bg-danger/10 border border-danger/40 rounded-lg p-3 mb-2">
      <div className="flex items-center gap-2 mb-2">
        <AlertTriangle className="w-4 h-4 text-danger shrink-0" />
        <span className="text-danger font-bold text-sm">BUG FOUND</span>
        {info.bugsInRuns && (
          <span className="text-[10px] text-text-dim font-mono ml-auto">
            {info.bugsInRuns} runs
          </span>
        )}
      </div>

      {/* Type classification */}
      {info.detectedType && (
        <div className="flex flex-wrap items-center gap-1.5 mb-2">
          <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">Detected:</span>
          <span className="text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold bg-danger/20 text-danger">
            {TYPE_LABELS[info.detectedType] ?? info.detectedType}
          </span>

          {info.predictedType && (
            <>
              <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold ml-2">Predicted:</span>
              <span className="text-[11px] px-2 py-0.5 rounded-full font-mono font-semibold bg-warning/20 text-warning">
                {TYPE_LABELS[info.predictedType] ?? info.predictedType}
              </span>

              {info.isMatch && (
                <span className="inline-flex items-center gap-0.5 text-[10px] px-1.5 py-0.5 rounded-full font-semibold bg-success/20 text-success border border-success/30">
                  <CheckCircle2 className="w-3 h-3" />
                  MATCH
                </span>
              )}
              {info.hasMismatch && (
                <span className="inline-flex items-center gap-0.5 text-[10px] px-1.5 py-0.5 rounded-full font-semibold bg-yellow-500/20 text-yellow-400 border border-yellow-400/30">
                  <XCircle className="w-3 h-3" />
                  MISMATCH
                </span>
              )}
            </>
          )}
        </div>
      )}

      {/* Raw message if no structured info parsed */}
      {!info.detectedType && (
        <div className="text-text-dim text-xs mb-2">{msg.data}</div>
      )}

      {info.detectedType && <BugExplanationPanel bugType={info.detectedType} />}

      {onRepair && (
        <button
          onClick={onRepair}
          className="flex items-center gap-1.5 px-3 py-1 mt-2 bg-success text-black rounded font-semibold text-xs hover:brightness-110 transition-all cursor-pointer"
        >
          <Wrench className="w-3 h-3 shrink-0" />
          Run Repair &rarr;
        </button>
      )}
    </div>
  )
}
