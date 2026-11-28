import { useMemo, useRef, useCallback } from 'react'
import { FileCode2 } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { useShiki } from '@/hooks/use-shiki'
import { buildHighlightedLines } from '@/lib/run-detail-helpers'
import { EmptyState } from '@/components/ui/empty-state'
import { Skeleton } from '@/components/ui/skeleton'

interface AnnotatedCodeViewerProps {
  entry: SessionEntry
  messages: WsMessage[]
}

const CPP_EXTENSIONS = new Set(['cpp', 'cc', 'hpp', 'cxx'])

function detectLanguage(fileName: string): 'cpp' | 'c' {
  const ext = fileName.split('.').pop()?.toLowerCase() ?? ''
  return CPP_EXTENSIONS.has(ext) ? 'cpp' : 'c'
}

export function AnnotatedCodeViewer({ entry, messages }: AnnotatedCodeViewerProps) {
  const { highlighter, isReady } = useShiki()
  const lineRefs = useRef<Map<number, HTMLDivElement>>(new Map())

  const source = entry.source ?? ''
  const fileName = entry.fileName
  const language = detectLanguage(fileName)
  const lineCount = source ? source.split('\n').length : 0

  const highlights = useMemo(() => buildHighlightedLines(messages), [messages])

  const tokens = useMemo(() => {
    if (!isReady || !highlighter || !source) return null
    return highlighter.codeToTokens(source, { lang: language, theme: 'github-dark' })
  }, [highlighter, isReady, source, language])

  const scrollToLine = useCallback((line: number) => {
    const el = lineRefs.current.get(line)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [])

  if (!source) {
    return (
      <div>
        <h3 className="text-sm font-semibold text-text-primary mb-3">Source Code</h3>
        <div className="bg-bg border border-border rounded-lg overflow-hidden">
          <EmptyState
            icon={FileCode2}
            title="No source available"
            description="Source code was not captured for this run"
          />
        </div>
      </div>
    )
  }

  if (!isReady || !tokens) {
    return (
      <div>
        <h3 className="text-sm font-semibold text-text-primary mb-3">Source Code</h3>
        <div className="bg-bg border border-border rounded-lg overflow-hidden p-4 space-y-2">
          {Array.from({ length: 12 }, (_, i) => (
            <Skeleton key={i} className="h-4 w-full" style={{ width: `${60 + Math.random() * 40}%` }} />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div>
      <h3 className="text-sm font-semibold text-text-primary mb-3">Source Code</h3>
      <div className="bg-bg border border-border rounded-lg overflow-hidden">
        {/* Sticky file header */}
        <div className="sticky top-0 z-10 flex items-center gap-2 px-3 py-2 bg-surface border-b border-border">
          <FileCode2 className="w-3.5 h-3.5 text-text-dim" />
          <span className="text-xs font-mono text-text-primary">{fileName}</span>
          <span className="px-1.5 py-0.5 text-[10px] rounded bg-accent/20 text-accent font-semibold uppercase">
            {language}
          </span>
          <span className="ml-auto text-[10px] text-text-dim font-mono">
            {lineCount} line{lineCount !== 1 ? 's' : ''}
          </span>
        </div>

        {/* Code lines */}
        <div className="overflow-x-auto">
          <pre className="text-[12px] leading-5 font-mono">
            {tokens.tokens.map((lineTokens, lineIdx) => {
              const lineNum = lineIdx + 1
              const hl = highlights[lineNum]
              const hlClass = hl ? hl.cls : ''

              return (
                <div
                  key={lineIdx}
                  ref={(el) => {
                    if (el) {
                      lineRefs.current.set(lineNum, el)
                    }
                  }}
                  className={`flex hover:bg-surface/50 ${
                    hlClass === 'hl-hint'
                      ? 'bg-yellow-400/10 border-l-2 border-yellow-400'
                      : hlClass === 'hl-bug'
                        ? 'bg-danger/10 border-l-2 border-danger'
                        : hlClass === 'hl-fix'
                          ? 'bg-success/10 border-l-2 border-success'
                          : hlClass === 'hl-prob'
                            ? 'bg-violet-400/10 border-l-2 border-violet-400'
                            : 'border-l-2 border-transparent'
                  }`}
                >
                  {/* Line number */}
                  <span className="select-none w-12 shrink-0 text-right pr-3 text-text-dim/40 text-[11px]">
                    {lineNum}
                  </span>

                  {/* Code content */}
                  <span className="flex-1 px-2 whitespace-pre">
                    {lineTokens.map((token, tokenIdx) => (
                      <span key={tokenIdx} style={{ color: token.color }}>
                        {token.content}
                      </span>
                    ))}
                  </span>

                  {/* Annotation */}
                  {hl?.annotation && (
                    <button
                      onClick={() => scrollToLine(lineNum)}
                      className="shrink-0 px-2 text-[10px] text-yellow-400/80 font-mono cursor-pointer hover:text-yellow-400 transition-colors"
                      title={hl.annotation}
                    >
                      {hl.annotation}
                    </button>
                  )}
                </div>
              )
            })}
          </pre>
        </div>
      </div>
    </div>
  )
}
