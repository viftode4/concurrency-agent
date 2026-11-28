import { useAppStore } from '@/stores/app-store'

export function BatchProgress() {
  const batchCurrentIndex = useAppStore(s => s.batchCurrentIndex)
  const batchQueue = useAppStore(s => s.batchQueue)
  const sessionHistory = useAppStore(s => s.sessionHistory)

  const total = batchQueue.length
  const current = batchCurrentIndex + 1
  const pct = total > 0 ? (current / total) * 100 : 0

  // Count results from current batch
  const batchFiles = new Set(batchQueue)
  const recentSessions = sessionHistory.filter(s => batchFiles.has(s.path))
  const bugs = recentSessions.filter(s => s.bugFound === true).length
  const inconclusive = recentSessions.filter(s => s.bugFound == null).length
  const clean = recentSessions.length - bugs - inconclusive

  return (
    <div className="flex items-center gap-3 px-4 py-2">
      <div className="flex-1 h-2 bg-surface-2 rounded-full overflow-hidden">
        <div
          className="h-full bg-accent rounded-full transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-text-dim whitespace-nowrap">
        {current}/{total} files
        {bugs > 0 && <span className="text-warning ml-2">{bugs} bugs</span>}
        {clean > 0 && <span className="text-green-400 ml-2">{clean} clean</span>}
        {inconclusive > 0 && <span className="text-yellow-500 ml-2">{inconclusive} inconclusive</span>}
      </span>
    </div>
  )
}
