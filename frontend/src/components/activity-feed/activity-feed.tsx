import React, { useEffect, useRef, useCallback, useState } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useWebSocket } from '@/hooks/use-websocket'
import type { WsMessage } from '@/types/ws'
import { PredictionCard } from '@/components/activity-feed/prediction-card'
import { HintCard } from '@/components/activity-feed/hint-card'
import { StepCard } from '@/components/activity-feed/step-card'
import { BugBanner } from '@/components/activity-feed/bug-banner'
import { ResultCard } from '@/components/activity-feed/result-card'
import { FeedFilters } from '@/components/activity-feed/feed-filters'
import { useFeedFilter } from '@/components/activity-feed/use-feed-filter'
import { ProbPredictionCard } from '@/components/activity-feed/prob-prediction-card'
import { SampleDot } from '@/components/activity-feed/sample-grid'
import { ProbRoundSummaryCard } from '@/components/activity-feed/prob-round-summary-card'
import { ResultsPanel } from '@/components/right-panel/results-panel'

const FeedItem = React.memo(function FeedItem({
  msg,
  onHighlight,
  onRepair,
}: {
  msg: WsMessage
  onHighlight: (line: number, cls: string, annotation: string) => void
  onRepair: () => void
}) {
  switch (msg.type) {
    case 'prediction':
      return <PredictionCard msg={msg} />

    case 'hint':
      return (
        <HintCard
          msg={msg}
          onClick={() =>
            onHighlight(msg.line, 'hl-hint', `${msg.thread}: ${msg.action}`)
          }
        />
      )

    case 'step':
      return <StepCard msg={msg} />

    case 'bug_found':
      return <BugBanner msg={msg} onRepair={onRepair} />

    case 'no_bug':
      return (
        <div className="bg-success/10 border border-success/30 rounded-lg p-3 mb-2 text-success text-sm font-semibold">
          No bugs detected
        </div>
      )

    case 'prob_prediction':
      return <ProbPredictionCard msg={msg} onHighlight={onHighlight} />

    case 'prob_sample_result':
      return <SampleDot msg={msg} />

    case 'prob_round_summary':
      return <ProbRoundSummaryCard msg={msg} />

    case 'result':
      return <ResultCard result={msg.data} />

    case 'round':
      return (
        <div className="text-[11px] text-text-dim font-mono py-1 mb-1 border-b border-border/30">
          Round {msg.round}/{msg.total} &mdash; {msg.strategy}
        </div>
      )

    case 'status':
      return (
        <div className="text-[11px] text-text-dim py-1 mb-1">{msg.data}</div>
      )

    case 'llm_request':
      return (
        <div className="text-[11px] text-accent animate-pulse-slow py-1 mb-1">
          Querying LLM...
        </div>
      )

    case 'error':
      return (
        <div className="text-[11px] text-danger bg-danger/10 rounded p-2 mb-2">
          {msg.data}
        </div>
      )

    case 'log':
      return (
        <div className="text-[11px] text-text-dim font-mono py-0.5">
          {msg.data}
        </div>
      )

    default:
      return null
  }
})

export function ActivityFeed({ width }: { width: number }) {
  const activeRun = useAppStore((s) => s.activeRun)
  const selectedFile = useAppStore((s) => s.selectedFile)
  const rounds = useAppStore((s) => s.rounds)
  const highlightLine = useAppStore((s) => s.highlightLine)
  const setAction = useAppStore((s) => s.setAction)
  const lastRunMessages = useAppStore((s) => s.lastRunMessages)
  const completedRunId = useAppStore((s) => s.completedRunId)
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const { connect } = useWebSocket()
  const bottomRef = useRef<HTMLDivElement>(null)
  const messages = activeRun?.messages ?? lastRunMessages

  const [completedSessionId, setCompletedSessionId] = useState<string | null>(null)

  // Track completed run ID for results panel
  useEffect(() => {
    if (completedRunId) {
      setCompletedSessionId(completedRunId)
      useAppStore.getState().setCompletedRunId(null)
    }
  }, [completedRunId])

  // Clear when a new run starts
  useEffect(() => {
    if (activeRun) {
      setCompletedSessionId(null)
    }
  }, [activeRun])

  const completedEntry = completedSessionId
    ? sessionHistory.find((e) => e.id === completedSessionId) ?? null
    : null

  // Phase-aware: show ResultsPanel when run completed (not during live execution)
  if (!activeRun && completedEntry) {
    return (
      <ResultsPanel
        entry={completedEntry}
        messages={completedEntry.messages ?? lastRunMessages}
        width={width}
      />
    )
  }

  const {
    searchQuery,
    setSearchQuery,
    disabledTypes,
    filteredMessages,
    hiddenCount,
    toggleGroup,
    clearFilters,
    hasActiveFilters,
  } = useFeedFilter(messages)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  const handleHighlight = useCallback(
    (line: number, cls: string, annotation: string) => {
      highlightLine(line, { cls: cls as 'hl-hint' | 'hl-bug' | 'hl-fix' | 'hl-prob', annotation })
    },
    [highlightLine],
  )

  const handleRepair = useCallback(() => {
    if (!selectedFile) return
    setAction('repair')
    connect('/ws/repair', { path: selectedFile, rounds })
  }, [selectedFile, setAction, connect, rounds])

  if (!activeRun && messages.length === 0 && !completedEntry) {
    return (
      <div style={{ width, minWidth: width }} className="border-l border-border bg-surface flex flex-col items-center justify-center text-text-dim text-xs p-4 gap-3 flex-shrink-0">
        <div className="text-sm font-semibold text-text-primary">Pipeline Activity</div>
        <div className="text-center leading-relaxed max-w-[260px]">
          Select a benchmark and click <span className="text-accent font-semibold">Run</span> to start.
          The LLM will predict dangerous thread interleavings, then Docker-based tools verify them.
        </div>
        <div className="w-full space-y-2 mt-2 text-[10px]">
          <div className="flex gap-2">
            <span className="text-accent font-bold w-[60px] text-right shrink-0">Detect</span>
            <span>Find bugs via delay injection (TSan) or controlled scheduling</span>
          </div>
          <div className="flex gap-2">
            <span className="text-purple font-bold w-[60px] text-right shrink-0">Ordering</span>
            <span>Predict minimum safe C11 memory orderings, verified by GenMC</span>
          </div>
          <div className="flex gap-2">
            <span className="text-success font-bold w-[60px] text-right shrink-0">Repair</span>
            <span>Auto-fix weak memory bugs by weakening orderings + re-verifying</span>
          </div>
        </div>
        <div className="border-t border-border pt-2 mt-1 text-[10px] text-center leading-relaxed max-w-[260px]">
          <span className="font-semibold text-text-primary">Tools:</span>{' '}
          TSan (ThreadSanitizer), GenMC (stateless model checker), Nidhugg (DPOR model checker)
        </div>
      </div>
    )
  }

  return (
    <div style={{ width, minWidth: width }} className="border-l border-border bg-surface flex flex-col flex-shrink-0">
      <FeedFilters
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        disabledTypes={disabledTypes}
        toggleGroup={toggleGroup}
        hiddenCount={hiddenCount}
        hasActiveFilters={hasActiveFilters}
        clearFilters={clearFilters}
      />
      <div className="flex-1 overflow-y-auto p-3">
        {filteredMessages.length === 0 && messages.length > 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-text-dim text-xs gap-2">
            <span>All {messages.length} messages hidden by filters</span>
            <button onClick={clearFilters} className="text-accent hover:underline text-xs">
              Clear filters
            </button>
          </div>
        ) : (
          filteredMessages.map(({ msg, originalIndex }) => (
            <FeedItem
              key={originalIndex}
              msg={msg}
              onHighlight={handleHighlight}
              onRepair={handleRepair}
            />
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
