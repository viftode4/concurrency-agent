import { CheckCircle2, XCircle, HelpCircle, AlertTriangle, ArrowRight, X } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import { buildPlainEnglishSummary } from '@/lib/run-summary'
import { extractRoundGroups } from '@/lib/run-detail-helpers'
import { navigate } from '@/hooks/use-hash-router'

interface CompletionBannerProps {
  entry: SessionEntry
  onDismiss: () => void
}

export function CompletionBanner({ entry, onDismiss }: CompletionBannerProps) {
  const messages = entry.messages ?? []
  const summary = buildPlainEnglishSummary(entry, messages)
  const roundGroups = extractRoundGroups(messages)
  const isZeroRound = entry.bugFound == null && roundGroups.length === 0

  const borderColor = entry.bugFound === true
    ? 'border-danger/50'
    : entry.bugFound === false
      ? 'border-success/50'
      : isZeroRound
        ? 'border-yellow-500/50'
        : 'border-border'

  const bgColor = entry.bugFound === true
    ? 'bg-danger/5'
    : entry.bugFound === false
      ? 'bg-success/5'
      : isZeroRound
        ? 'bg-yellow-500/5'
        : 'bg-surface'

  const VerdictIcon = entry.bugFound === true
    ? XCircle
    : entry.bugFound === false
      ? CheckCircle2
      : isZeroRound
        ? AlertTriangle
        : HelpCircle

  const verdictColor = entry.bugFound === true
    ? 'text-danger'
    : entry.bugFound === false
      ? 'text-success'
      : isZeroRound
        ? 'text-yellow-500'
        : 'text-text-dim'

  const verdictText = entry.bugFound === true
    ? 'Bug Found'
    : entry.bugFound === false
      ? 'Clean'
      : isZeroRound
        ? 'No Rounds Completed'
        : 'Inconclusive'

  return (
    <div className={`${bgColor} ${borderColor} border-2 rounded-lg p-3 mb-2 animate-in fade-in slide-in-from-bottom-2 duration-300`}>
      <div className="flex items-start gap-3">
        <VerdictIcon className={`w-5 h-5 ${verdictColor} shrink-0 mt-0.5`} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-sm font-bold ${verdictColor}`}>{verdictText}</span>
            <span className="text-xs text-text-dim font-mono">{entry.fileName}</span>
          </div>
          <p className="text-xs text-text-secondary leading-relaxed">{summary}</p>
          <div className="flex items-center gap-2 mt-2">
            <button
              onClick={() => navigate(`/run/${entry.id}`)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-semibold bg-accent/20 text-accent hover:bg-accent/30 transition-colors"
            >
              View Full Report
              <ArrowRight className="w-3 h-3" />
            </button>
            <button
              onClick={onDismiss}
              className="inline-flex items-center gap-1 px-2 py-1 rounded text-xs text-text-dim hover:text-text-primary hover:bg-surface transition-colors"
            >
              Dismiss
            </button>
          </div>
        </div>
        <button
          onClick={onDismiss}
          className="text-text-dim hover:text-text-primary transition-colors shrink-0"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  )
}
