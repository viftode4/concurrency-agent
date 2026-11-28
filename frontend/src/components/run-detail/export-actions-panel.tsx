import { useState, useMemo } from 'react'
import { Download, Copy, Play, Wrench, ChevronDown, ChevronRight, Terminal, FileText, Check } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { downloadRunJSON, downloadRunCSV, copyPaperSummary, downloadHTMLReport } from '@/lib/export-run'
import { getWsMessageColor } from '@/lib/run-detail-helpers'
import { usePromptQuery, useGroundTruthQuery } from '@/hooks/queries'
import { navigate } from '@/hooks/use-hash-router'

interface ExportActionsPanelProps {
  entry: SessionEntry
  messages: WsMessage[]
}

export function ExportActionsPanel({ entry, messages }: ExportActionsPanelProps) {
  const [copied, setCopied] = useState(false)
  const [rawOpen, setRawOpen] = useState(false)
  const promptQuery = usePromptQuery(entry.path, entry.mode ?? 'unified')
  const groundTruthQuery = useGroundTruthQuery(entry.path)

  const handleCopy = async () => {
    await copyPaperSummary(entry, messages)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-text-primary">Export & Actions</h3>

      {/* Export buttons */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => downloadRunJSON(entry)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-surface border border-border text-text-primary hover:bg-surface/80 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          Download JSON
        </button>
        <button
          onClick={() => downloadRunCSV(entry)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-surface border border-border text-text-primary hover:bg-surface/80 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          Download CSV
        </button>
        <button
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-surface border border-border text-text-primary hover:bg-surface/80 transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-success" /> : <Copy className="w-3.5 h-3.5" />}
          {copied ? 'Copied!' : 'Copy Paper Summary'}
        </button>
        <button
          onClick={() => downloadHTMLReport(entry, messages, groundTruthQuery.data?.known_bug_types)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-accent/20 text-accent hover:bg-accent/30 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          HTML Report
        </button>
      </div>

      {/* Action buttons */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => navigate('/')}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-accent/20 text-accent hover:bg-accent/30 transition-colors"
        >
          <Play className="w-3.5 h-3.5" />
          Run Again
        </button>
        {entry.bugFound === true && (
          <button
            onClick={() => navigate('/')}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold bg-success/20 text-success hover:bg-success/30 transition-colors"
          >
            <Wrench className="w-3.5 h-3.5" />
            Run Repair
          </button>
        )}
      </div>

      {/* Collapsible Raw Data */}
      <div className="border border-border rounded-lg overflow-hidden">
        <button
          onClick={() => setRawOpen((p) => !p)}
          className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-surface/50 transition-colors"
        >
          {rawOpen ? (
            <ChevronDown className="w-3.5 h-3.5 text-text-dim" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-text-dim" />
          )}
          <span className="text-xs font-semibold text-text-primary">Raw Data</span>
          <span className="ml-auto text-[10px] text-text-dim font-mono">
            {messages.length} message{messages.length !== 1 ? 's' : ''}
          </span>
        </button>

        {rawOpen && (
          <div className="border-t border-border px-3 pb-3 space-y-4">
            {/* WebSocket Messages */}
            <RawMessageLog messages={messages} />

            {/* LLM Prompt */}
            {promptQuery.data && (
              <div className="mt-3">
                <div className="flex items-center gap-2 mb-2">
                  <FileText className="w-3.5 h-3.5 text-text-dim" />
                  <span className="text-xs font-semibold text-text-primary">LLM Prompt</span>
                  <span className="px-1.5 py-0.5 text-[10px] rounded bg-accent/20 text-accent font-semibold uppercase">
                    {promptQuery.data.mode}
                  </span>
                  <span className="ml-auto flex gap-3 text-[10px] text-text-dim font-mono">
                    <span>{promptQuery.data.char_count.toLocaleString()} chars</span>
                    <span>{promptQuery.data.line_count} lines</span>
                  </span>
                </div>
                <pre className="text-[11px] font-mono text-text-dim leading-4 bg-surface/50 rounded p-3 overflow-x-auto whitespace-pre max-h-[400px] overflow-y-auto">
                  {promptQuery.data.prompt}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

const AUTO_EXPAND_TYPES = new Set(['prediction', 'bug_found', 'result'])

function RawMessageLog({ messages }: { messages: WsMessage[] }) {
  const defaultExpanded = useMemo(() => {
    const set = new Set<number>()
    messages.forEach((msg, idx) => {
      if (AUTO_EXPAND_TYPES.has(msg.type)) set.add(idx)
    })
    return set
  }, [messages])

  const [expanded, setExpanded] = useState<Set<number>>(defaultExpanded)

  const toggleExpanded = (idx: number) => {
    setExpanded((prev) => {
      const next = new Set(prev)
      if (next.has(idx)) next.delete(idx)
      else next.add(idx)
      return next
    })
  }

  return (
    <div className="pt-3">
      <div className="flex items-center gap-2 mb-2">
        <Terminal className="w-3.5 h-3.5 text-text-dim" />
        <span className="text-xs font-semibold text-text-primary">WebSocket Messages</span>
      </div>
      <div className="space-y-1 max-h-[600px] overflow-y-auto">
        {messages.map((msg, idx) => {
          const isOpen = expanded.has(idx)
          const colorCls = getWsMessageColor(msg.type)
          const json = JSON.stringify(msg, null, 2)

          return (
            <div key={idx} className="border border-border/50 rounded">
              <button
                onClick={() => toggleExpanded(idx)}
                className="w-full flex items-center gap-2 px-2 py-1.5 hover:bg-surface/50 transition-colors text-left"
              >
                {isOpen ? (
                  <ChevronDown className="w-3 h-3 text-text-dim shrink-0" />
                ) : (
                  <ChevronRight className="w-3 h-3 text-text-dim shrink-0" />
                )}
                <span className={`px-1.5 py-0.5 text-[10px] rounded font-semibold uppercase ${colorCls}`}>
                  {msg.type}
                </span>
                <span className="text-[10px] text-text-dim font-mono">#{idx + 1}</span>
              </button>
              {isOpen && (
                <div className="px-3 pb-2">
                  <pre className="text-[11px] font-mono text-text-dim leading-4 bg-surface/50 rounded p-2 overflow-x-auto whitespace-pre">
                    {json}
                  </pre>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
