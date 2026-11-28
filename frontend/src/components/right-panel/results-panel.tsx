import { useState, useMemo } from 'react'
import { ArrowRight, Download, FileText, Layers, MessageSquareText, Link2 } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { EvidenceChain } from './evidence-chain'
import { RoundTimeline } from '@/components/run-detail/round-timeline'
import { buildPlainEnglishSummary } from '@/lib/run-summary'
import { navigate } from '@/hooks/use-hash-router'
import { downloadRunJSON, downloadHTMLReport } from '@/lib/export-run'
import { useGroundTruthQuery } from '@/hooks/queries'

type Tab = 'evidence' | 'rounds' | 'feed'

const TABS: { id: Tab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'evidence', label: 'Evidence', icon: Link2 },
  { id: 'rounds', label: 'Rounds', icon: Layers },
  { id: 'feed', label: 'Raw Log', icon: MessageSquareText },
]

interface ResultsPanelProps {
  entry: SessionEntry
  messages: WsMessage[]
  width: number
}

export function ResultsPanel({ entry, messages, width }: ResultsPanelProps) {
  const [activeTab, setActiveTab] = useState<Tab>('evidence')
  const summary = useMemo(() => buildPlainEnglishSummary(entry, messages), [entry, messages])
  const { data: groundTruth } = useGroundTruthQuery(entry.path)

  const verdictColor = entry.bugFound === true
    ? 'border-danger/40 bg-danger/5'
    : entry.bugFound === false
      ? 'border-success/40 bg-success/5'
      : 'border-yellow-500/40 bg-yellow-500/5'

  const verdictText = entry.bugFound === true
    ? 'Bug Found'
    : entry.bugFound === false
      ? 'Clean'
      : 'Inconclusive'

  const verdictTextColor = entry.bugFound === true
    ? 'text-danger'
    : entry.bugFound === false
      ? 'text-success'
      : 'text-yellow-500'

  return (
    <div
      style={{ width, minWidth: width }}
      className="border-l border-border bg-surface flex flex-col flex-shrink-0 animate-in fade-in duration-300"
    >
      {/* Verdict Header */}
      <div className={`px-3 py-2.5 border-b ${verdictColor}`}>
        <div className="flex items-center justify-between mb-1">
          <span className={`text-sm font-bold ${verdictTextColor} uppercase tracking-wide`}>
            {verdictText}
          </span>
          <span className="text-[10px] text-text-dim font-mono">{entry.elapsed.toFixed(1)}s</span>
        </div>
        <p className="text-[11px] text-text-secondary leading-relaxed line-clamp-2">{summary}</p>
      </div>

      {/* Tab Bar */}
      <div className="flex border-b border-border bg-bg/50">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex-1 flex items-center justify-center gap-1.5 px-2 py-1.5 text-[11px] font-medium transition-colors ${
              activeTab === tab.id
                ? 'text-accent border-b-2 border-accent bg-accent/5'
                : 'text-text-dim hover:text-text-primary hover:bg-surface/50'
            }`}
          >
            <tab.icon className="w-3 h-3" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-3">
        {activeTab === 'evidence' && (
          <EvidenceChain entry={entry} messages={messages} />
        )}

        {activeTab === 'rounds' && (
          <RoundTimeline messages={messages} />
        )}

        {activeTab === 'feed' && (
          <RawLogView messages={messages} />
        )}
      </div>

      {/* Action Bar */}
      <div className="border-t border-border px-3 py-2 flex items-center gap-2 bg-bg/50">
        <button
          onClick={() => navigate(`/run/${entry.id}`)}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-[11px] font-semibold bg-accent/20 text-accent hover:bg-accent/30 transition-colors"
        >
          View Full Report
          <ArrowRight className="w-3 h-3" />
        </button>
        <button
          onClick={() => downloadHTMLReport(entry, messages, groundTruth?.known_bug_types)}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-[11px] font-semibold bg-surface border border-border text-text-dim hover:text-text-primary transition-colors"
        >
          <FileText className="w-3 h-3" />
          Report
        </button>
        <button
          onClick={() => downloadRunJSON(entry)}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-[11px] font-semibold bg-surface border border-border text-text-dim hover:text-text-primary transition-colors"
        >
          <Download className="w-3 h-3" />
          JSON
        </button>
      </div>
    </div>
  )
}

/** Compact raw message list — reuses the same rendering as ActivityFeed but in a scrollable container */
function RawLogView({ messages }: { messages: WsMessage[] }) {
  return (
    <div className="space-y-0.5">
      {messages.length === 0 && (
        <div className="text-xs text-text-dim text-center py-4">No messages recorded</div>
      )}
      {messages.map((msg, i) => (
        <RawLogItem key={i} msg={msg} index={i} />
      ))}
    </div>
  )
}

function RawLogItem({ msg, index }: { msg: WsMessage; index: number }) {
  const colorMap: Record<string, string> = {
    round: 'text-accent',
    prediction: 'text-purple',
    hint: 'text-yellow-400',
    step: 'text-blue-400',
    bug_found: 'text-danger',
    no_bug: 'text-success',
    result: 'text-success',
    llm_request: 'text-orange-400',
    prob_prediction: 'text-purple',
    prob_sample_result: 'text-blue-400',
    prob_round_summary: 'text-accent',
    error: 'text-danger',
  }

  const color = colorMap[msg.type] ?? 'text-text-dim'

  return (
    <div className="flex items-start gap-1.5 text-[10px] font-mono py-0.5">
      <span className="text-text-dim/50 w-5 text-right shrink-0">#{index + 1}</span>
      <span className={`uppercase font-semibold shrink-0 w-[72px] ${color}`}>{msg.type}</span>
      <span className="text-text-dim truncate">
        {'data' in msg && typeof msg.data === 'string' ? msg.data.slice(0, 120) : ''}
      </span>
    </div>
  )
}
