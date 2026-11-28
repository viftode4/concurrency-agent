import { useMemo } from 'react'
import {
  CheckCircle2,
  XCircle,
  HelpCircle,
  FileCode,
  Clock,
  RotateCw,
  Cpu,
  Activity,
  Layers,
  Code2,
} from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { extractPredictedBugTypes, extractDetectedBugTypes } from '@/lib/run-detail-helpers'
import { useGroundTruthQuery } from '@/hooks/queries'
import { RunPlainSummary } from './run-plain-summary'

const BUG_TYPE_LABELS: Record<string, { label: string; color: string }> = {
  data_race: { label: 'Data Race', color: 'text-red-400 bg-red-400/10' },
  atomicity_violation: { label: 'Atomicity Violation', color: 'text-orange-400 bg-orange-400/10' },
  order_violation: { label: 'Order Violation', color: 'text-yellow-400 bg-yellow-400/10' },
  deadlock: { label: 'Deadlock', color: 'text-purple-400 bg-purple-400/10' },
  weak_memory: { label: 'Weak Memory', color: 'text-blue-400 bg-blue-400/10' },
  assertion_violation: { label: 'Assertion Violation', color: 'text-pink-400 bg-pink-400/10' },
  unknown: { label: 'Unknown', color: 'text-text-dim bg-white/5' },
}

interface RunSummaryHeaderProps {
  entry: SessionEntry
  messages: WsMessage[]
}

function VerdictBanner({ bugFound }: { bugFound: boolean | null }) {
  if (bugFound === true) {
    return (
      <div className="flex items-center gap-3 rounded-lg border px-4 py-3 bg-danger/10 border-danger/30">
        <XCircle className="w-5 h-5 text-danger shrink-0" />
        <span className="text-sm font-bold text-danger tracking-wide uppercase">Bug Found</span>
      </div>
    )
  }

  if (bugFound === false) {
    return (
      <div className="flex items-center gap-3 rounded-lg border px-4 py-3 bg-success/10 border-success/30">
        <CheckCircle2 className="w-5 h-5 text-success shrink-0" />
        <span className="text-sm font-bold text-success tracking-wide uppercase">Clean</span>
      </div>
    )
  }

  return (
    <div className="flex items-center gap-3 rounded-lg border px-4 py-3 bg-white/5 border-border">
      <HelpCircle className="w-5 h-5 text-text-dim shrink-0" />
      <span className="text-sm font-bold text-text-dim tracking-wide uppercase">Inconclusive</span>
    </div>
  )
}

function MetadataItem({
  icon: Icon,
  label,
  children,
}: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  children: React.ReactNode
}) {
  return (
    <div className="flex items-start gap-2">
      <Icon className="w-3.5 h-3.5 text-text-dim mt-0.5 shrink-0" />
      <div className="min-w-0">
        <div className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">
          {label}
        </div>
        <div className="text-xs text-text-primary mt-0.5">{children}</div>
      </div>
    </div>
  )
}

function BugTypeBadge({ type }: { type: string }) {
  const config = BUG_TYPE_LABELS[type] ?? BUG_TYPE_LABELS.unknown
  return (
    <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${config.color}`}>
      {config.label}
    </span>
  )
}

function BugTypeRow({ label, types }: { label: string; types: string[] }) {
  return (
    <div className="flex items-center gap-2 flex-wrap">
      <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold w-20 shrink-0">
        {label}
      </span>
      {types.length === 0 ? (
        <span className="text-[10px] text-text-dim italic">None</span>
      ) : (
        types.map((t) => <BugTypeBadge key={t} type={t} />)
      )}
    </div>
  )
}

export function RunSummaryHeader({ entry, messages }: RunSummaryHeaderProps) {
  const { data: groundTruth } = useGroundTruthQuery(entry.path)

  const predictedTypes = useMemo(() => extractPredictedBugTypes(messages), [messages])
  const detectedTypes = useMemo(() => extractDetectedBugTypes(messages), [messages])
  const expectedTypes = useMemo(() => groundTruth?.known_bug_types ?? [], [groundTruth])

  const linesOfCode = useMemo(
    () => (entry.source ? entry.source.split('\n').length : null),
    [entry.source],
  )

  const matchesExpected = useMemo(() => {
    if (expectedTypes.length === 0 && detectedTypes.length === 0) return true
    if (expectedTypes.length === 0 || detectedTypes.length === 0) return false
    const expectedSet = new Set(expectedTypes)
    const detectedSet = new Set(detectedTypes)
    if (expectedSet.size !== detectedSet.size) return false
    return [...expectedSet].every((t) => detectedSet.has(t))
  }, [expectedTypes, detectedTypes])

  return (
    <div className="space-y-4">
      {/* Verdict banner */}
      <VerdictBanner bugFound={entry.bugFound} />

      {/* Plain English summary + metrics */}
      <RunPlainSummary entry={entry} messages={messages} />

      {/* Metadata grid */}
      <div className="bg-bg border border-border rounded-lg p-3">
        <h3 className="text-sm font-semibold text-text-primary mb-3">Run Metadata</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <MetadataItem icon={FileCode} label="File">
            <span className="font-mono text-[11px]">{entry.fileName}</span>
            <span className="block font-mono text-[10px] text-text-dim truncate">
              {entry.path}
            </span>
          </MetadataItem>

          <MetadataItem icon={Activity} label="Action">
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-accent/20 text-accent">
              {entry.action}
            </span>
          </MetadataItem>

          <MetadataItem icon={Layers} label="Mode">
            <span>{entry.mode ?? 'default'}</span>
          </MetadataItem>

          <MetadataItem icon={Cpu} label="Memory Model">
            <span className="uppercase">{entry.memoryModel ?? 'N/A'}</span>
          </MetadataItem>

          <MetadataItem icon={Clock} label="Wall Time">
            <span>{entry.elapsed.toFixed(1)}s</span>
          </MetadataItem>

          <MetadataItem icon={RotateCw} label="Rounds">
            <span>{entry.rounds ?? 'N/A'}</span>
          </MetadataItem>

          {linesOfCode !== null && (
            <MetadataItem icon={Code2} label="Lines of Code">
              <span>{linesOfCode}</span>
            </MetadataItem>
          )}
        </div>
      </div>

      {/* Bug Type Comparison */}
      <div className="bg-bg border border-border rounded-lg p-3">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-text-primary">Bug Type Comparison</h3>
          {expectedTypes.length > 0 && (
            <span
              className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                matchesExpected
                  ? 'bg-success/10 text-success'
                  : 'bg-danger/10 text-danger'
              }`}
            >
              {matchesExpected ? 'MATCH' : 'MISMATCH'}
            </span>
          )}
        </div>
        <div className="space-y-2">
          <BugTypeRow label="Expected" types={expectedTypes} />
          <BugTypeRow label="Predicted" types={predictedTypes} />
          <BugTypeRow label="Detected" types={detectedTypes} />
        </div>
      </div>
    </div>
  )
}
