import type { SessionEntry } from '@/types/state'

export function sessionsToJSON(sessions: SessionEntry[]): string {
  return JSON.stringify(sessions, null, 2)
}

export function sessionsToCSV(sessions: SessionEntry[]): string {
  const header = 'File,Action,Mode,Result,Elapsed,Timestamp'
  const rows = sessions.map(s => {
    const file = s.fileName.replace(/,/g, ';')
    const result = s.bugFound ? 'bug' : s.bugFound === false ? 'clean' : 'unknown'
    const elapsed = s.elapsed ?? ''
    const ts = s.timestamp ? new Date(s.timestamp).toISOString() : ''
    return `${file},${s.action},${s.mode ?? ''},${result},${elapsed},${ts}`
  })
  return [header, ...rows].join('\n')
}

export function downloadBlob(content: string, filename: string, mime: string): void {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

export async function copyToClipboard(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    const ta = document.createElement('textarea')
    ta.value = text
    ta.style.position = 'fixed'
    ta.style.left = '-9999px'
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
}

export function formatSessionSummary(sessions: SessionEntry[]): string {
  if (sessions.length === 0) return 'No sessions recorded.'
  const bugs = sessions.filter(s => s.bugFound).length
  const clean = sessions.length - bugs
  const lines = [
    `Session Summary — ${sessions.length} runs`,
    `Bugs found: ${bugs} | Clean: ${clean}`,
    '',
    ...sessions.map((s, i) => {
      const result = s.bugFound ? 'BUG' : 'clean'
      return `${i + 1}. ${s.fileName} [${s.action}] → ${result}${s.elapsed ? ` (${s.elapsed}s)` : ''}`
    })
  ]
  return lines.join('\n')
}

export { buildPaperSummary as buildRunPaperSummary } from '@/lib/export-run'
