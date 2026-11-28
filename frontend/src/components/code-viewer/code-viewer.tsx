import { useEffect, useMemo, useRef, useState } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useShiki } from '@/hooks/use-shiki'
import { useGroundTruthQuery } from '@/hooks/queries'
import { FileCode, Copy, Check, AlertTriangle, Bug, Shield } from 'lucide-react'
import { toast } from 'sonner'
import type { LineHighlight } from '@/types/state'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState } from '@/components/ui/empty-state'

const BUG_TYPE_LABELS: Record<string, { label: string; color: string; icon: typeof Bug }> = {
  data_race: { label: 'Data Race', color: 'text-red-400 bg-red-400/10 border-red-400/30', icon: Bug },
  atomicity_violation: { label: 'Atomicity Violation', color: 'text-orange-400 bg-orange-400/10 border-orange-400/30', icon: AlertTriangle },
  order_violation: { label: 'Order Violation', color: 'text-yellow-400 bg-yellow-400/10 border-yellow-400/30', icon: AlertTriangle },
  deadlock: { label: 'Deadlock', color: 'text-purple-400 bg-purple-400/10 border-purple-400/30', icon: Bug },
  weak_memory: { label: 'Weak Memory', color: 'text-blue-400 bg-blue-400/10 border-blue-400/30', icon: Shield },
  assertion_violation: { label: 'Assertion Violation', color: 'text-pink-400 bg-pink-400/10 border-pink-400/30', icon: AlertTriangle },
  unknown: { label: 'Unknown', color: 'text-text-dim bg-white/5 border-border', icon: Bug },
}

function detectLang(fileName: string): 'cpp' | 'c' {
  const ext = fileName.split('.').pop()?.toLowerCase() ?? ''
  return ['cpp', 'cc', 'hpp', 'cxx'].includes(ext) ? 'cpp' : 'c'
}

export function CodeViewer() {
  const selectedFile = useAppStore((s) => s.selectedFile)
  const currentSource = useAppStore((s) => s.currentSource)
  const currentFileName = useAppStore((s) => s.currentFileName)
  const highlightedLines = useAppStore((s) => s.highlightedLines)
  const { highlighter, isReady } = useShiki()
  const { data: groundTruth } = useGroundTruthQuery(selectedFile)
  const containerRef = useRef<HTMLDivElement>(null)
  const [copied, setCopied] = useState(false)

  function handleCopy() {
    navigator.clipboard.writeText(currentSource)
    setCopied(true)
    toast.success('Copied to clipboard')
    setTimeout(() => setCopied(false), 2000)
  }

  // Scroll highlighted line into view
  useEffect(() => {
    const lineNums = Object.keys(highlightedLines).map(Number)
    if (lineNums.length === 0) return
    const target = lineNums[lineNums.length - 1]
    const el = document.getElementById(`line-${target}`)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [highlightedLines])

  const rendered = useMemo(() => {
    if (!highlighter || !currentSource) return null

    const lang = detectLang(currentFileName)
    const { tokens } = highlighter.codeToTokens(currentSource, {
      lang,
      theme: 'github-dark',
    })

    return tokens.map((lineTokens, i) => {
      const lineNum = i + 1
      const hl: LineHighlight | undefined = highlightedLines[lineNum]
      const cls = `code-line ${hl?.cls ?? ''}`

      return (
        <div key={lineNum} id={`line-${lineNum}`} className={cls}>
          <span className="line-number">{lineNum}</span>
          {lineTokens.map((token, j) => (
            <span key={j} style={{ color: token.color }}>
              {token.content}
            </span>
          ))}
          {hl?.annotation && (
            <span className="annotation">{hl.annotation}</span>
          )}
        </div>
      )
    })
  }, [currentSource, highlighter, highlightedLines, currentFileName])

  // No file selected
  if (!selectedFile) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <EmptyState
          icon={FileCode}
          title="No file selected"
          description="Select a benchmark file from the sidebar"
        />
      </div>
    )
  }

  // Loading shiki
  if (!isReady) {
    return (
      <div className="flex-1 overflow-hidden">
        <div className="space-y-2 p-4">
          {Array.from({ length: 12 }).map((_, i) => (
            <Skeleton key={i} className="h-4" style={{ width: `${Math.random() * 40 + 40}%` }} />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div ref={containerRef} className="overflow-auto flex-1">
      <div className="sticky top-0 z-10 bg-surface/95 backdrop-blur-sm border-b border-border flex items-center gap-2 px-3 py-1.5">
        <FileCode className="w-3.5 h-3.5 text-accent shrink-0" />
        <span className="font-mono text-xs text-text-primary truncate">
          {currentFileName}
        </span>
        <span className="rounded bg-bg border border-border px-1.5 py-0.5 text-[10px] font-mono text-text-dim">
          {detectLang(currentFileName) === 'cpp' ? 'C++' : 'C'}
        </span>
        <span className="text-[10px] text-text-dim">
          {currentSource.split('\n').length} lines
        </span>

        {/* Ground truth bug type badges */}
        {groundTruth && groundTruth.known_bug_types.length === 0 && (
          <>
            <span className="text-border mx-0.5">|</span>
            <span className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold text-success bg-success/10 border-success/30">
              <Check className="w-3 h-3" />
              Clean (no bug expected)
            </span>
          </>
        )}
        {groundTruth?.known_bug_types && groundTruth.known_bug_types.length > 0 && (
          <>
            <span className="text-border mx-0.5">|</span>
            <span className="text-[10px] uppercase tracking-wider text-text-dim font-semibold">Expected:</span>
            {groundTruth.known_bug_types.map((bt) => {
              const info = BUG_TYPE_LABELS[bt] ?? BUG_TYPE_LABELS['unknown']
              const Icon = info.icon
              return (
                <span
                  key={bt}
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${info.color}`}
                >
                  <Icon className="w-3 h-3" />
                  {info.label}
                </span>
              )
            })}
          </>
        )}

        <div className="ml-auto">
          <button
            onClick={handleCopy}
            className="flex items-center gap-1 px-2 py-1 rounded text-xs text-text-dim hover:text-text-primary hover:bg-white/[0.05] transition-colors"
          >
            {copied ? (
              <Check className="w-3.5 h-3.5 text-success" />
            ) : (
              <Copy className="w-3.5 h-3.5" />
            )}
            {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      </div>
      <pre className="font-mono text-[12.5px] leading-none">
        {rendered}
      </pre>
    </div>
  )
}
