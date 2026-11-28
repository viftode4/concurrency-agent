import { useMemo, useRef, useEffect, useState } from 'react'
import { useAppStore } from '@/stores/app-store'
import { DetailBackButton } from './detail-back-button'
import { RunSummaryHeader } from './run-summary-header'
import { RoundTimeline } from './round-timeline'
import { AnnotatedCodeViewer } from './annotated-code-viewer'
import { ExportActionsPanel } from './export-actions-panel'
import { BaselinesComparison } from './baselines-comparison'
import { EmptyState } from '@/components/ui/empty-state'
import { FileWarning } from 'lucide-react'

interface RunDetailPageProps {
  sessionId: string
}

const SECTIONS = ['summary', 'rounds', 'code', 'export', 'baselines'] as const
type SectionId = (typeof SECTIONS)[number]

const SECTION_LABELS: Record<SectionId, string> = {
  summary: 'Summary',
  rounds: 'Round Timeline',
  code: 'Source Code',
  export: 'Export & Actions',
  baselines: 'Baselines',
}

export function RunDetailPage({ sessionId }: RunDetailPageProps) {
  const entry = useAppStore((s) => s.sessionHistory.find((e) => e.id === sessionId))
  const [activeSection, setActiveSection] = useState<SectionId>('summary')
  const sectionRefs = useRef<Record<SectionId, HTMLDivElement | null>>({
    summary: null,
    rounds: null,
    code: null,
    export: null,
    baselines: null,
  })

  const messages = useMemo(() => entry?.messages ?? [], [entry?.messages])
  const hasBaselines = useMemo(
    () => entry?.result?.baseline_results && entry.result.baseline_results.length > 0,
    [entry?.result?.baseline_results],
  )

  // IntersectionObserver for sticky nav highlighting
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        for (const obs of entries) {
          if (obs.isIntersecting) {
            setActiveSection(obs.target.id as SectionId)
          }
        }
      },
      { rootMargin: '-80px 0px -60% 0px', threshold: 0.1 },
    )

    for (const id of SECTIONS) {
      const el = sectionRefs.current[id]
      if (el) observer.observe(el)
    }

    return () => observer.disconnect()
  }, [entry])

  if (!entry) {
    return (
      <div className="flex flex-col h-screen bg-bg">
        <div className="p-4">
          <DetailBackButton />
        </div>
        <div className="flex-1 flex items-center justify-center">
          <EmptyState
            icon={FileWarning}
            title="Run not found"
            description="This session may have expired or been cleared"
          />
        </div>
      </div>
    )
  }

  function scrollToSection(id: SectionId) {
    sectionRefs.current[id]?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <div className="flex flex-col h-screen bg-bg">
      {/* Sticky top bar */}
      <div className="sticky top-0 z-30 bg-bg/95 backdrop-blur-sm border-b border-border">
        <div className="flex items-center gap-4 px-4 py-2">
          <DetailBackButton />
          <div className="h-4 w-px bg-border" />
          <nav className="flex gap-1">
            {SECTIONS.map((id) => {
              if (id === 'baselines' && !hasBaselines) return null
              return (
                <button
                  key={id}
                  onClick={() => scrollToSection(id)}
                  className={`px-2.5 py-1 rounded text-xs transition-colors ${
                    activeSection === id
                      ? 'bg-accent/20 text-accent font-semibold'
                      : 'text-text-dim hover:text-text-primary hover:bg-surface'
                  }`}
                >
                  {SECTION_LABELS[id]}
                </button>
              )
            })}
          </nav>
          <span className="ml-auto text-xs text-text-dim font-mono">
            {entry.fileName}
          </span>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto">
        <div className="max-w-6xl mx-auto px-4 py-6 space-y-8">
          <div id="summary" ref={(el) => { sectionRefs.current.summary = el }}>
            <RunSummaryHeader entry={entry} messages={messages} />
          </div>

          <div id="rounds" ref={(el) => { sectionRefs.current.rounds = el }}>
            <RoundTimeline messages={messages} />
          </div>

          <div id="code" ref={(el) => { sectionRefs.current.code = el }}>
            <AnnotatedCodeViewer entry={entry} messages={messages} />
          </div>

          <div id="export" ref={(el) => { sectionRefs.current.export = el }}>
            <ExportActionsPanel entry={entry} messages={messages} />
          </div>

          {hasBaselines && (
            <div id="baselines" ref={(el) => { sectionRefs.current.baselines = el }}>
              <BaselinesComparison entry={entry} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
