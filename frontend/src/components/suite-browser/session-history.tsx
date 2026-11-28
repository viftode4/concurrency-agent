import { useAppStore } from '@/stores/app-store'
import { useSourceCode } from '@/hooks/use-source-code'
import { AlertCircle, CheckCircle2 } from 'lucide-react'

const actionColors: Record<string, string> = {
  detect: 'text-accent bg-accent/10 border-accent/20',
  ordering: 'text-purple bg-purple/10 border-purple/20',
  repair: 'text-orange bg-orange/10 border-orange/20',
}

function formatElapsed(seconds: number): string {
  const secs = Math.round(seconds)
  if (secs < 60) return `${secs}s`
  return `${Math.floor(secs / 60)}m${secs % 60}s`
}

export function SessionHistory() {
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const { selectFile } = useSourceCode()

  if (sessionHistory.length === 0) {
    return (
      <div className="px-4 py-3 text-xs text-text-dim text-center">
        No runs yet
      </div>
    )
  }

  const displayHistory = sessionHistory.slice(0, 10)
  const hasMore = sessionHistory.length > 10

  return (
    <div className="overflow-y-auto">
      {displayHistory.map((entry) => (
        <button
          key={entry.id}
          onClick={() => selectFile(entry.path)}
          className="w-full flex items-center gap-2 px-3 py-1.5 text-left hover:bg-white/[0.03] transition-colors cursor-pointer"
        >
          <span className="font-mono text-[11px] text-text-primary truncate flex-1">
            {entry.fileName}
          </span>
          <span
            className={`rounded-full px-1.5 py-px text-[9px] font-semibold border ${actionColors[entry.action] ?? 'text-text-dim'}`}
          >
            {entry.action}
          </span>
          {entry.bugFound === true && (
            <AlertCircle className="w-3.5 h-3.5 text-danger shrink-0" />
          )}
          {entry.bugFound === false && (
            <CheckCircle2 className="w-3.5 h-3.5 text-success shrink-0" />
          )}
          <span className="text-[10px] text-text-dim font-mono">
            {formatElapsed(entry.elapsed)}
          </span>
        </button>
      ))}
      {hasMore && (
        <button
          onClick={() => {
            useAppStore.getState().setDrawerTab('sessions')
          }}
          className="w-full text-xs text-accent hover:underline py-2"
        >
          Show all ({sessionHistory.length})
        </button>
      )}
    </div>
  )
}
