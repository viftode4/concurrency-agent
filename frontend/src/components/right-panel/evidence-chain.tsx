import { useMemo } from 'react'
import {
  Database,
  Brain,
  Play,
  FileOutput,
  CheckCircle2,
  XCircle,
  HelpCircle,
  BarChart3,
} from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { extractRoundGroups, extractPredictedBugTypes, extractDetectedBugTypes } from '@/lib/run-detail-helpers'
import { useGroundTruthQuery } from '@/hooks/queries'
import { getStrategyInfo } from '@/lib/strategy-labels'
import type { PassResult } from '@/types/api'

const BUG_LABELS: Record<string, string> = {
  data_race: 'Data Race',
  atomicity_violation: 'Atomicity Violation',
  order_violation: 'Order Violation',
  deadlock: 'Deadlock',
  weak_memory: 'Weak Memory',
  assertion_violation: 'Assertion Violation',
  unknown: 'Unknown',
}

function bugLabel(type: string): string {
  return BUG_LABELS[type] ?? type.replace(/_/g, ' ')
}

interface EvidenceChainProps {
  entry: SessionEntry
  messages: WsMessage[]
}

interface ChainStep {
  id: string
  icon: React.ComponentType<{ className?: string }>
  title: string
  color: string // border + icon color
  content: React.ReactNode
}

export function EvidenceChain({ entry, messages }: EvidenceChainProps) {
  const { data: groundTruth } = useGroundTruthQuery(entry.path)
  const roundGroups = useMemo(() => extractRoundGroups(messages), [messages])
  const predictedTypes = useMemo(() => extractPredictedBugTypes(messages), [messages])
  const detectedTypes = useMemo(() => extractDetectedBugTypes(messages), [messages])
  const expectedTypes = useMemo(() => groundTruth?.known_bug_types ?? [], [groundTruth])

  const bugRound = roundGroups.find((r) => r.bugFound !== null)
  const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
  const strategyLabel = strategies.map((s) => getStrategyInfo(s).label).join(', ')

  const totalHints = roundGroups.reduce((sum, r) => sum + r.hints.length, 0)
  const totalSteps = roundGroups.reduce((sum, r) => sum + r.steps.length, 0)

  // Build evidence chain steps
  const steps: ChainStep[] = []

  // 1. Ground Truth
  steps.push({
    id: 'ground-truth',
    icon: Database,
    title: 'Ground Truth',
    color: expectedTypes.length > 0 ? 'border-text-dim/40 text-text-dim' : 'border-text-dim/20 text-text-dim',
    content: (
      <div className="space-y-1">
        {expectedTypes.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">Expected:</span>
            {expectedTypes.map((t) => (
              <span key={t} className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-danger/15 text-danger">
                {bugLabel(t)}
              </span>
            ))}
          </div>
        ) : (
          <span className="text-[11px] text-text-dim italic">
            {groundTruth ? 'Clean file (no bugs expected)' : 'No ground truth available'}
          </span>
        )}
        {groundTruth?.explanation && (
          <p className="text-[10px] text-text-dim italic mt-1">{groundTruth.explanation}</p>
        )}
      </div>
    ),
  })

  // 2. LLM Prediction
  const prediction = bugRound?.prediction ?? roundGroups[0]?.prediction
  steps.push({
    id: 'prediction',
    icon: Brain,
    title: prediction
      ? `LLM Prediction (${Math.round(prediction.confidence * 100)}% confidence)`
      : 'LLM Prediction',
    color: 'border-purple/40 text-purple',
    content: (
      <div className="space-y-2">
        {predictedTypes.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">Predicted:</span>
            {predictedTypes.map((t) => (
              <span key={t} className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-purple/15 text-purple">
                {bugLabel(t)}
              </span>
            ))}
          </div>
        ) : (
          <span className="text-[11px] text-text-dim italic">No bug type predicted</span>
        )}
        {prediction && (
          <div className="text-[11px] text-text-secondary leading-relaxed line-clamp-3">
            {prediction.data}
          </div>
        )}
        {(totalHints > 0 || totalSteps > 0) && (
          <div className="flex gap-3 text-[10px] text-text-dim">
            {totalHints > 0 && <span>{totalHints} delay hint{totalHints !== 1 ? 's' : ''}</span>}
            {totalSteps > 0 && <span>{totalSteps} schedule step{totalSteps !== 1 ? 's' : ''}</span>}
          </div>
        )}
      </div>
    ),
  })

  // 3. Tool Execution
  steps.push({
    id: 'execution',
    icon: Play,
    title: 'Tool Execution',
    color: 'border-accent/40 text-accent',
    content: (
      <div className="space-y-1.5">
        <div className="flex items-center gap-2 text-[11px]">
          <span className="text-text-dim">Strategy:</span>
          <span className="font-semibold text-text-primary">{strategyLabel || 'N/A'}</span>
        </div>
        <div className="flex items-center gap-2 text-[11px]">
          <span className="text-text-dim">Rounds:</span>
          <span className="font-semibold text-text-primary">
            {roundGroups.length}{bugRound ? ` (bug found round ${bugRound.round})` : ''}
          </span>
        </div>
        {bugRound && bugRound.hints.length > 0 && (
          <div className="text-[10px] text-text-dim">
            Delays injected at line{bugRound.hints.length !== 1 ? 's' : ''}{' '}
            {bugRound.hints.map((h) => h.line).join(', ')}
          </div>
        )}
      </div>
    ),
  })

  // 4. Tool Output
  const sanitizerOutput = bugRound?.bugFound?.data
    ?? roundGroups.find((r) => r.noBug)?.messages.find((m) => m.type === 'no_bug')?.data
  steps.push({
    id: 'output',
    icon: FileOutput,
    title: 'Tool Output',
    color: entry.bugFound === true
      ? 'border-danger/40 text-danger'
      : entry.bugFound === false
        ? 'border-success/40 text-success'
        : 'border-text-dim/40 text-text-dim',
    content: (
      <div className="space-y-1.5">
        {detectedTypes.length > 0 ? (
          <div className="flex flex-wrap gap-1.5">
            <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">Detected:</span>
            {detectedTypes.map((t) => (
              <span key={t} className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-danger/15 text-danger">
                {bugLabel(t)}
              </span>
            ))}
          </div>
        ) : (
          <span className="text-[11px] text-success font-semibold">No bugs detected</span>
        )}
        {sanitizerOutput && (
          <pre className="text-[10px] font-mono text-text-dim leading-3.5 bg-bg/50 rounded p-2 max-h-[80px] overflow-y-auto whitespace-pre-wrap break-words">
            {sanitizerOutput.slice(0, 500)}
          </pre>
        )}
      </div>
    ),
  })

  // 5. Verdict
  const predictionMatchesTruth = expectedTypes.length > 0 && detectedTypes.length > 0
    && detectedTypes.some((d) => expectedTypes.includes(d))
  const predictionMatchesPredicted = predictedTypes.length > 0 && detectedTypes.length > 0
    && detectedTypes.some((d) => predictedTypes.includes(d))

  const VerdictIcon = entry.bugFound === true ? XCircle
    : entry.bugFound === false ? CheckCircle2
      : HelpCircle

  steps.push({
    id: 'verdict',
    icon: VerdictIcon,
    title: 'Verdict',
    color: entry.bugFound === true
      ? 'border-danger/60 text-danger'
      : entry.bugFound === false
        ? 'border-success/60 text-success'
        : 'border-yellow-500/60 text-yellow-500',
    content: (
      <div className="space-y-2">
        <div className="flex flex-wrap gap-1.5">
          {entry.bugFound === true && expectedTypes.length > 0 && (
            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
              predictionMatchesTruth ? 'bg-success/15 text-success' : 'bg-danger/15 text-danger'
            }`}>
              {predictionMatchesTruth ? 'MATCH' : 'MISMATCH'} vs ground truth
            </span>
          )}
          {entry.bugFound === true && predictedTypes.length > 0 && (
            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
              predictionMatchesPredicted ? 'bg-success/15 text-success' : 'bg-yellow-500/15 text-yellow-500'
            }`}>
              LLM {predictionMatchesPredicted ? 'predicted correctly' : 'predicted wrong type'}
            </span>
          )}
          {entry.bugFound === true && (
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-danger/15 text-danger">
              CONFIRMED by tool
            </span>
          )}
          {entry.bugFound === false && (
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-success/15 text-success">
              No bugs found
            </span>
          )}
          {entry.bugFound == null && (
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-yellow-500/15 text-yellow-500">
              Inconclusive
            </span>
          )}
        </div>
        <div className="text-[11px] text-text-secondary">
          {entry.bugFound === true
            ? `Bug verified by ${strategyLabel} in ${entry.elapsed.toFixed(1)}s across ${roundGroups.length} round${roundGroups.length !== 1 ? 's' : ''}.`
            : entry.bugFound === false
              ? `${roundGroups.length} round${roundGroups.length !== 1 ? 's' : ''} completed in ${entry.elapsed.toFixed(1)}s with no bugs detected.`
              : `Analysis completed in ${entry.elapsed.toFixed(1)}s. Result was inconclusive.`}
        </div>
      </div>
    ),
  })

  // Baseline comparison
  const baselineResults = entry.result?.baseline_results ?? []
  const passResults = entry.result?.pass_results ?? []

  return (
    <div className="space-y-1">
      {steps.map((step, i) => (
        <div key={step.id} className="flex gap-2.5">
          {/* Timeline column */}
          <div className="flex flex-col items-center w-5 shrink-0">
            <div className={`w-5 h-5 rounded-full flex items-center justify-center border-2 ${step.color} bg-bg`}>
              <step.icon className="w-2.5 h-2.5" />
            </div>
            {i < steps.length - 1 && (
              <div className="w-px flex-1 bg-border/50 my-0.5" />
            )}
          </div>

          {/* Content column */}
          <div className="flex-1 pb-3 min-w-0">
            <div className={`text-[11px] font-semibold mb-1 ${step.color.split(' ').pop()}`}>
              {step.title}
            </div>
            {step.content}
          </div>
        </div>
      ))}

      {/* Baseline Comparison */}
      {(baselineResults.length > 0 || passResults.length > 0) && (
        <BaselineComparison passResults={passResults} baselineResults={baselineResults} />
      )}
    </div>
  )
}

function BaselineComparison({
  passResults,
  baselineResults,
}: {
  passResults: PassResult[]
  baselineResults: PassResult[]
}) {
  const allResults = [...passResults, ...baselineResults]
  if (allResults.length <= 1) return null

  return (
    <div className="mt-2 border border-border rounded-lg p-3 bg-bg/50">
      <div className="flex items-center gap-1.5 mb-2">
        <BarChart3 className="w-3.5 h-3.5 text-accent" />
        <span className="text-[11px] font-semibold text-text-primary">Strategy Comparison</span>
      </div>
      <div className="space-y-1.5">
        {allResults.map((r, i) => {
          const info = getStrategyInfo(r.strategy)
          const found = r.bugs_found > 0
          return (
            <div key={i} className="flex items-center justify-between text-[11px]">
              <span className="text-text-secondary truncate mr-2">{info.label}</span>
              <div className="flex items-center gap-2 shrink-0">
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                  found ? 'bg-danger/15 text-danger' : 'bg-success/15 text-success'
                }`}>
                  {found ? `${r.bugs_found} bug${r.bugs_found !== 1 ? 's' : ''}` : 'clean'}
                </span>
                <span className="text-[10px] text-text-dim font-mono">
                  {r.total_executions ?? r.total_schedules} runs
                </span>
                <span className="text-[10px] text-text-dim font-mono">
                  {r.time_to_first_bug_s != null ? `${r.time_to_first_bug_s.toFixed(1)}s` : `${r.wall_time_s.toFixed(1)}s`}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
