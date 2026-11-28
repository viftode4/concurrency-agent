import { Download, FileSpreadsheet, ClipboardCopy } from 'lucide-react'
import { toast } from 'sonner'
import { useAppStore } from '@/stores/app-store'
import { sessionsToJSON, sessionsToCSV, downloadBlob, copyToClipboard, formatSessionSummary } from '@/lib/export'

export function ExportToolbar() {
  const sessionHistory = useAppStore(s => s.sessionHistory)
  const disabled = sessionHistory.length === 0

  return (
    <div className="flex items-center gap-2 px-3 py-2 border-b border-border">
      <button
        disabled={disabled}
        onClick={() => {
          downloadBlob(sessionsToJSON(sessionHistory), 'sessions.json', 'application/json')
        }}
        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium rounded-md
          bg-surface-2 text-text-dim hover:text-text hover:bg-surface-3
          disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
      >
        <Download className="w-3.5 h-3.5" />
        Download JSON
      </button>
      <button
        disabled={disabled}
        onClick={() => {
          downloadBlob(sessionsToCSV(sessionHistory), 'sessions.csv', 'text/csv')
        }}
        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium rounded-md
          bg-surface-2 text-text-dim hover:text-text hover:bg-surface-3
          disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
      >
        <FileSpreadsheet className="w-3.5 h-3.5" />
        Download CSV
      </button>
      <button
        disabled={disabled}
        onClick={async () => {
          await copyToClipboard(formatSessionSummary(sessionHistory))
          toast.success('Summary copied to clipboard')
        }}
        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium rounded-md
          bg-surface-2 text-text-dim hover:text-text hover:bg-surface-3
          disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
      >
        <ClipboardCopy className="w-3.5 h-3.5" />
        Copy Summary
      </button>
    </div>
  )
}
