import { PageLayout } from '@/components/nav/page-layout'
import { useAppStore } from '@/stores/app-store'
import { navigate } from '@/hooks/use-hash-router'
import { getStrategyInfo } from '@/lib/strategy-labels'
import { extractRoundGroups, extractDetectedBugTypes } from '@/lib/run-detail-helpers'

export function ScansListPage() {
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const isRunning = useAppStore((s) => s.activeRun !== null)

  return (
    <PageLayout>
      <h1 className="text-lg font-semibold text-[#e6edf3] mb-4">Scans</h1>

      {sessionHistory.length === 0 ? (
        <div className="text-sm text-[#8b949e] py-12 text-center">
          No scans yet. Click "New Scan" to run your first analysis.
        </div>
      ) : (
        <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#21262d]">
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">File</th>
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Result</th>
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Strategy</th>
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Time</th>
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">When</th>
              </tr>
            </thead>
            <tbody>
              {sessionHistory.map((entry) => {
                const messages = entry.messages ?? []
                const roundGroups = extractRoundGroups(messages)
                const detected = extractDetectedBugTypes(messages)
                const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
                const strategyLabel = strategies.map((s) => getStrategyInfo(s).label).join(', ') || entry.mode || '—'

                const isScanRunning = isRunning && entry.elapsed === 0

                const dotColor = isScanRunning ? 'transparent'
                  : entry.bugFound === true ? '#f85149'
                    : entry.bugFound === false ? '#3fb950' : '#484f58'

                const resultText = isScanRunning ? 'running...'
                  : entry.bugFound === true
                    ? detected[0]?.replace(/_/g, ' ') ?? 'bug found'
                    : entry.bugFound === false ? 'clean' : 'inconclusive'

                const ago = getTimeAgo(entry.timestamp)

                return (
                  <tr
                    key={entry.id}
                    className="border-b border-[#21262d]/30 hover:bg-[#1c2128] cursor-pointer"
                    onClick={() => navigate(`/scans/${entry.id}`)}
                  >
                    <td className="px-3 py-2 font-mono text-xs text-[#e6edf3]">{entry.fileName}</td>
                    <td className="px-3 py-2">
                      <span className="inline-flex items-center gap-1.5 text-xs">
                        {isScanRunning ? (
                          <span className="w-3 h-3 border-[1.5px] border-[#21262d] border-t-[#e6edf3] rounded-full animate-spin inline-block" />
                        ) : (
                          <span className="w-2 h-2 rounded-full inline-block" style={{ background: dotColor }} />
                        )}
                        {resultText}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-xs text-[#8b949e]">{strategyLabel}</td>
                    <td className="px-3 py-2 text-xs font-mono text-[#8b949e]">{entry.elapsed.toFixed(1)}s</td>
                    <td className="px-3 py-2 text-xs text-[#8b949e]">{ago}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </PageLayout>
  )
}

function getTimeAgo(ts: number): string {
  const seconds = Math.floor((Date.now() - ts) / 1000)
  if (seconds < 60) return 'just now'
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  return new Date(ts).toLocaleDateString()
}
