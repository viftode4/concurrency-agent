import { useState, useMemo } from 'react'
import { useAppStore } from '@/stores/app-store'
import { ExportToolbar } from './export-toolbar'
import { EmptyState } from '@/components/ui/empty-state'
import { History, ExternalLink, Eye, Bug, Clock, BarChart3 } from 'lucide-react'
import { navigate } from '@/hooks/use-hash-router'

const PAGE_SIZE = 20

function ActionBadge({ action }: { action: string }) {
  const colors: Record<string, string> = {
    detect: 'bg-accent/20 text-accent',
    ordering: 'bg-purple/20 text-purple',
    repair: 'bg-success/20 text-success',
  }

  return (
    <span
      className={`px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase ${colors[action] ?? 'bg-border text-text-dim'}`}
    >
      {action}
    </span>
  )
}

function ResultBadge({ bugFound }: { bugFound: boolean | null }) {
  if (bugFound === null) {
    return (
      <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-border text-text-dim">
        N/A
      </span>
    )
  }

  return bugFound ? (
    <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-danger/20 text-danger">
      Bug Found
    </span>
  ) : (
    <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-success/20 text-success">
      Clean
    </span>
  )
}

function SessionStatsBar({ sessions }: { sessions: { bugFound: boolean | null; elapsed: number }[] }) {
  const stats = useMemo(() => {
    const total = sessions.length
    const bugs = sessions.filter((s) => s.bugFound === true).length
    const clean = sessions.filter((s) => s.bugFound === false).length
    const inconclusive = total - bugs - clean
    const avgTime = total > 0 ? sessions.reduce((sum, s) => sum + s.elapsed, 0) / total : 0
    const detectRate = total > 0 ? ((bugs / total) * 100).toFixed(0) : '0'
    return { total, bugs, clean, inconclusive, avgTime, detectRate }
  }, [sessions])

  return (
    <div className="grid grid-cols-4 gap-2 px-3 py-2 border-b border-border">
      <div className="bg-bg rounded-lg px-3 py-1.5">
        <div className="flex items-center gap-1 mb-0.5">
          <History className="w-3 h-3 text-text-dim" />
          <span className="text-[9px] uppercase tracking-wider text-text-dim font-semibold">Runs</span>
        </div>
        <span className="text-sm font-bold text-text-primary">{stats.total}</span>
      </div>
      <div className="bg-bg rounded-lg px-3 py-1.5">
        <div className="flex items-center gap-1 mb-0.5">
          <Bug className="w-3 h-3 text-danger" />
          <span className="text-[9px] uppercase tracking-wider text-text-dim font-semibold">Bugs</span>
        </div>
        <span className="text-sm font-bold text-danger">{stats.bugs}</span>
        <span className="text-[10px] text-text-dim ml-1">/ {stats.clean} clean</span>
      </div>
      <div className="bg-bg rounded-lg px-3 py-1.5">
        <div className="flex items-center gap-1 mb-0.5">
          <BarChart3 className="w-3 h-3 text-accent" />
          <span className="text-[9px] uppercase tracking-wider text-text-dim font-semibold">Detect Rate</span>
        </div>
        <span className="text-sm font-bold text-accent">{stats.detectRate}%</span>
      </div>
      <div className="bg-bg rounded-lg px-3 py-1.5">
        <div className="flex items-center gap-1 mb-0.5">
          <Clock className="w-3 h-3 text-text-dim" />
          <span className="text-[9px] uppercase tracking-wider text-text-dim font-semibold">Avg Time</span>
        </div>
        <span className="text-sm font-bold text-text-primary">{stats.avgTime.toFixed(1)}s</span>
      </div>
    </div>
  )
}

export function SessionRuns() {
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const [page, setPage] = useState(0)

  if (sessionHistory.length === 0) {
    return (
      <EmptyState
        icon={History}
        title="No runs yet"
        description="Select a file and run detection to see session history"
        className="h-full"
      />
    )
  }

  const totalPages = Math.ceil(sessionHistory.length / PAGE_SIZE)
  const pagedSessions = sessionHistory.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

  return (
    <div>
      <SessionStatsBar sessions={sessionHistory} />
      <ExportToolbar />
      <div className="p-2">
      <table className="w-full text-xs">
        <thead>
          <tr className="text-text-dim text-left border-b border-border">
            <th className="px-3 py-2 font-medium">File</th>
            <th className="px-3 py-2 font-medium">Action</th>
            <th className="px-3 py-2 font-medium">Mode</th>
            <th className="px-3 py-2 font-medium">Result</th>
            <th className="px-3 py-2 font-medium text-right">Time</th>
            <th className="px-3 py-2 font-medium w-16"></th>
          </tr>
        </thead>
        <tbody>
          {pagedSessions.map((entry) => (
            <tr
              key={entry.id}
              className="border-b border-border/50 hover:bg-surface/50 cursor-pointer group"
              onClick={() => navigate(`/run/${entry.id}`)}
            >
              <td className="px-3 py-2 font-mono text-text-primary">
                <span className="flex items-center gap-1.5">
                  {entry.fileName}
                  <ExternalLink className="w-3 h-3 text-text-dim opacity-0 group-hover:opacity-100 transition-opacity" />
                </span>
              </td>
              <td className="px-3 py-2">
                <ActionBadge action={entry.action} />
              </td>
              <td className="px-3 py-2 text-text-dim">
                {entry.mode ?? '\u2014'}
              </td>
              <td className="px-3 py-2">
                <ResultBadge bugFound={entry.bugFound} />
              </td>
              <td className="px-3 py-2 text-right font-mono text-text-dim">
                {entry.elapsed.toFixed(1)}s
              </td>
              <td className="px-3 py-2 text-right">
                <button
                  onClick={(e) => { e.stopPropagation(); navigate(`/run/${entry.id}`) }}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-accent/20 text-accent hover:bg-accent/30 transition-colors"
                >
                  <Eye className="w-3 h-3" />
                  View
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-3 py-2 border-t border-border text-xs text-text-dim">
          <button
            disabled={page === 0}
            onClick={() => setPage(p => p - 1)}
            className="px-2 py-1 rounded hover:bg-surface-2 disabled:opacity-40"
          >
            Previous
          </button>
          <span>Page {page + 1} of {totalPages}</span>
          <button
            disabled={page >= totalPages - 1}
            onClick={() => setPage(p => p + 1)}
            className="px-2 py-1 rounded hover:bg-surface-2 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}
