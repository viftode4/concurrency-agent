import { useAppStore } from '@/stores/app-store'
import { useElapsedTimer } from '@/hooks/use-elapsed-timer'
import { extractRoundGroups, extractPredictedBugTypes, extractDetectedBugTypes } from '@/lib/run-detail-helpers'
import { getStrategyInfo } from '@/lib/strategy-labels'
import { XCircle, CheckCircle2, HelpCircle, Loader2, AlertTriangle } from 'lucide-react'

export function VerdictBar() {
  const activeRun = useAppStore((s) => s.activeRun)
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const lastRunMessages = useAppStore((s) => s.lastRunMessages)
  const elapsed = useElapsedTimer(!!activeRun)

  // During execution: compact progress bar
  if (activeRun && activeRun.step !== 'idle') {
    const { currentRound, totalRounds, step } = activeRun
    const roundLabel = totalRounds > 0 ? `Round ${currentRound}/${totalRounds}` : null

    const stepLabel = step === 'init' ? 'Initializing'
      : step === 'llm' ? 'Querying LLM'
        : step === 'execution' ? 'Executing'
          : step === 'result' ? 'Processing results'
            : ''

    return (
      <div className="flex items-center gap-3 px-4 py-1.5 bg-accent/5 border-b border-accent/20">
        <Loader2 className="w-3.5 h-3.5 text-accent animate-spin shrink-0" />
        {roundLabel && (
          <span className="text-[11px] font-mono font-semibold text-accent">{roundLabel}</span>
        )}
        <span className="text-[11px] text-text-secondary">{stepLabel}</span>
        <span className="ml-auto text-[11px] font-mono text-text-dim">{elapsed.toFixed(1)}s</span>
      </div>
    )
  }

  // After completion: show verdict for last run
  const lastEntry = sessionHistory[0]
  if (!lastEntry || lastRunMessages.length === 0) return null

  const messages = lastEntry.messages ?? lastRunMessages
  const roundGroups = extractRoundGroups(messages)
  const predictedTypes = extractPredictedBugTypes(messages)
  const detectedTypes = extractDetectedBugTypes(messages)
  const bugRound = roundGroups.find((r) => r.bugFound !== null)
  const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
  const strategyLabel = strategies.map((s) => getStrategyInfo(s).label).join(', ')
  const predictionCorrect = predictedTypes.length > 0 && detectedTypes.length > 0
    && detectedTypes.some((d) => predictedTypes.includes(d))

  if (lastEntry.bugFound === true) {
    const bugType = detectedTypes[0]?.replace(/_/g, ' ') ?? 'bug'
    const confidence = bugRound?.prediction
      ? `${Math.round(bugRound.prediction.confidence * 100)}%`
      : null
    const roundInfo = bugRound ? `round ${bugRound.round}/${bugRound.total}` : ''

    return (
      <div className="flex items-center gap-2 px-4 py-1.5 bg-danger/5 border-b border-danger/20">
        <XCircle className="w-3.5 h-3.5 text-danger shrink-0" />
        <span className="text-[11px] font-bold text-danger uppercase">Bug Found</span>
        <span className="text-[11px] text-text-secondary">
          {bugType} in {lastEntry.fileName}
        </span>
        {confidence && (
          <>
            <span className="text-text-dim">·</span>
            <span className="text-[11px] text-text-secondary">
              LLM {predictionCorrect ? 'predicted correctly' : 'missed type'} ({confidence})
            </span>
          </>
        )}
        {roundInfo && (
          <>
            <span className="text-text-dim">·</span>
            <span className="text-[11px] text-text-secondary">
              Confirmed {roundInfo} via {strategyLabel}
            </span>
          </>
        )}
        <span className="ml-auto text-[11px] font-mono text-text-dim">{lastEntry.elapsed.toFixed(1)}s</span>
      </div>
    )
  }

  if (lastEntry.bugFound === false) {
    return (
      <div className="flex items-center gap-2 px-4 py-1.5 bg-success/5 border-b border-success/20">
        <CheckCircle2 className="w-3.5 h-3.5 text-success shrink-0" />
        <span className="text-[11px] font-bold text-success uppercase">Clean</span>
        <span className="text-[11px] text-text-secondary">{lastEntry.fileName}</span>
        <span className="text-text-dim">·</span>
        <span className="text-[11px] text-text-secondary">
          {roundGroups.length} round{roundGroups.length !== 1 ? 's' : ''} completed via {strategyLabel}
        </span>
        <span className="ml-auto text-[11px] font-mono text-text-dim">{lastEntry.elapsed.toFixed(1)}s</span>
      </div>
    )
  }

  // Inconclusive
  const isZeroRound = roundGroups.length === 0
  return (
    <div className="flex items-center gap-2 px-4 py-1.5 bg-yellow-500/5 border-b border-yellow-500/20">
      {isZeroRound
        ? <AlertTriangle className="w-3.5 h-3.5 text-yellow-500 shrink-0" />
        : <HelpCircle className="w-3.5 h-3.5 text-yellow-500 shrink-0" />}
      <span className="text-[11px] font-bold text-yellow-500 uppercase">
        {isZeroRound ? 'No Rounds Completed' : 'Inconclusive'}
      </span>
      <span className="text-[11px] text-text-secondary">{lastEntry.fileName}</span>
      <span className="ml-auto text-[11px] font-mono text-text-dim">{lastEntry.elapsed.toFixed(1)}s</span>
    </div>
  )
}
