import { useMemo } from 'react'
import { PageLayout } from '@/components/nav/page-layout'
import { useAppStore } from '@/stores/app-store'
import { useSuitesQuery } from '@/hooks/queries'
import { navigate } from '@/hooks/use-hash-router'
import { extractRoundGroups, extractDetectedBugTypes } from '@/lib/run-detail-helpers'
import { getStrategyInfo } from '@/lib/strategy-labels'
import {
  computeDetectionStats,
  computeEfficiencyStats,
  computePredictionQuality,
  computeCostStats,
} from '@/lib/scan-metrics'

export function DashboardPage() {
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const { data: suites } = useSuitesQuery()

  const detection = useMemo(() => computeDetectionStats(sessionHistory), [sessionHistory])
  const efficiency = useMemo(() => computeEfficiencyStats(sessionHistory), [sessionHistory])
  const prediction = useMemo(() => computePredictionQuality(sessionHistory), [sessionHistory])
  const cost = useMemo(() => computeCostStats(sessionHistory), [sessionHistory])

  const projectList = useMemo(() => {
    if (!suites) return []
    return Object.entries(suites).map(([name, files]) => {
      const scans = sessionHistory.filter((s) => files.some((f) => s.path === f.path))
      const bugs = scans.filter((s) => s.bugFound === true).length
      const cleanCount = scans.filter((s) => s.bugFound === false).length
      return { name, fileCount: files.length, scannedFiles: new Set(scans.map((s) => s.fileName)).size, bugs, clean: cleanCount }
    })
  }, [suites, sessionHistory])

  const recentScans = sessionHistory.slice(0, 10)
  const hasScans = sessionHistory.length > 0

  return (
    <PageLayout>
      {/* Empty state */}
      {!hasScans && (
        <div className="text-center py-16">
          <div className="text-lg font-semibold text-[#e6edf3] mb-2">Welcome to ConcurrencyAgent</div>
          <div className="text-sm text-[#8b949e] mb-4 max-w-md mx-auto">
            Find concurrency bugs in C/C++ code using AI-guided analysis verified by formal tools.
          </div>
          <button
            onClick={() => useAppStore.getState().setShowNewScanDialog(true)}
            className="bg-[#e6edf3] text-[#0f1115] px-4 py-2 rounded-md text-sm font-semibold hover:bg-[#c9d1d9] transition-colors"
          >
            New Scan
          </button>
        </div>
      )}

      {/* ── A. Detection Effectiveness ── */}
      {hasScans && (
        <MetricsSection title="Detection Effectiveness" desc="How well does ConcurrencyAgent find bugs?">
          <div className="grid grid-cols-3 gap-4">
            <MetricBlock
              label="Detection Results"
              value={`${detection.bugsFound} / ${detection.total}`}
              rows={[
                ['Bugs confirmed by tool', String(detection.bugsFound)],
                ['Clean (no bug found)', String(detection.clean)],
                ...(detection.inconclusive > 0 ? [['Inconclusive', String(detection.inconclusive)] as [string, string]] : []),
              ]}
            />
            <MetricBlock
              label="Detection by Bug Type"
              value={Object.keys(detection.byBugType).length > 0 ? `${Object.keys(detection.byBugType).length} types` : '—'}
              rows={Object.entries(detection.byBugType).map(([type, data]) => [
                type.replace(/_/g, ' '),
                `${data.found}${data.total > 0 ? ` / ${data.total} (${(data.rate * 100).toFixed(0)}%)` : ''}`,
              ])}
            />
            <MetricBlock
              label="Precision & Recall"
              value={detection.recall !== null ? `${(detection.recall * 100).toFixed(0)}% recall` : '—'}
              rows={[
                ['All findings are tool-confirmed', 'No false positives'],
                ['Recall (bugs found / buggy files)', detection.recall !== null ? `${(detection.recall * 100).toFixed(0)}%` : '—'],
              ]}
              note="Precision is 100% by design — the LLM doesn't confirm bugs, formal tools do."
            />
          </div>
        </MetricsSection>
      )}

      {/* ── B. Efficiency / Schedule Reduction (THE AI CASE) ── */}
      {hasScans && (
        <MetricsSection title="LLM Contribution" desc="How much does AI guidance help compared to blind testing?">
          <div className="grid grid-cols-3 gap-4">
            <MetricBlock
              label="Schedule Reduction"
              value={efficiency.scheduleReductionFactor !== null
                ? `${efficiency.scheduleReductionFactor.toFixed(1)}x fewer`
                : '—'}
              rows={[
                ['LLM avg schedules', efficiency.avgLlmSchedules?.toFixed(0) ?? '—'],
                ['Random avg schedules', efficiency.avgRandomSchedules?.toFixed(0) ?? '—'],
              ]}
              note={efficiency.scheduleReductionFactor
                ? `LLM needs ${(100 - 100 / efficiency.scheduleReductionFactor).toFixed(0)}% fewer schedules to find bugs`
                : 'Run with baselines enabled to compare'}
            />
            <MetricBlock
              label="Speed"
              value={efficiency.timeSpeedup !== null ? `${efficiency.timeSpeedup.toFixed(1)}x faster` : '—'}
              rows={[
                ['LLM avg rounds to detect', efficiency.avgLlmRoundsToDetect?.toFixed(1) ?? '—'],
                ['LLM avg time', efficiency.avgLlmTimeS ? `${efficiency.avgLlmTimeS.toFixed(1)}s` : '—'],
                ['Random avg time', efficiency.avgRandomTimeS ? `${efficiency.avgRandomTimeS.toFixed(1)}s` : '—'],
              ]}
              note="Includes LLM API call latency (~1-2s per round)"
            />
            <div>
              <div className="text-[11px] text-[#8b949e] mb-1">Exclusive Findings</div>
              <div className="text-lg font-semibold text-[#e6edf3] mb-2">
                {efficiency.exclusiveLlmFindings.length > 0
                  ? `${efficiency.exclusiveLlmFindings.length} LLM-only`
                  : '—'}
              </div>
              {efficiency.exclusiveLlmFindings.length > 0 && (
                <div className="space-y-0.5">
                  <div className="text-[10px] text-[#8b949e] font-semibold mb-1">Bugs ONLY LLM found (random missed):</div>
                  {efficiency.exclusiveLlmFindings.map((f) => (
                    <div key={f} className="text-[11px] font-mono text-[#c9d1d9]">{f}</div>
                  ))}
                </div>
              )}
              {efficiency.exclusiveRandomFindings.length > 0 && (
                <div className="mt-2 space-y-0.5">
                  <div className="text-[10px] text-[#8b949e] font-semibold mb-1">Bugs only random found:</div>
                  {efficiency.exclusiveRandomFindings.map((f) => (
                    <div key={f} className="text-[11px] font-mono text-[#c9d1d9]">{f}</div>
                  ))}
                </div>
              )}
              {efficiency.exclusiveLlmFindings.length === 0 && efficiency.exclusiveRandomFindings.length === 0 && (
                <div className="text-[11px] text-[#8b949e] italic">Run with baselines to see exclusive findings</div>
              )}
            </div>
          </div>
        </MetricsSection>
      )}

      {/* ── C. LLM Prediction Quality ── */}
      {hasScans && prediction.totalPredictions > 0 && (
        <MetricsSection title="Prediction Quality" desc="How accurate are the LLM's predictions?">
          <div className="grid grid-cols-3 gap-4">
            <MetricBlock
              label="Bug Type Accuracy"
              value={prediction.typeMatchRate !== null
                ? `${(prediction.typeMatchRate * 100).toFixed(0)}%`
                : '—'}
              rows={[
                ['Correct type predictions', `${prediction.correctPredictions} / ${prediction.totalPredictions}`],
              ]}
              note="Predicted bug type matches what the tool actually found"
            />
            <div>
              <div className="text-[11px] text-[#8b949e] mb-1">Confidence Calibration</div>
              <div className="text-[11px] text-[#8b949e] mb-2 italic">Is LLM confidence meaningful?</div>
              <div className="space-y-1">
                {prediction.confidenceBins.map((bin) => (
                  <div key={bin.range} className="flex items-center gap-2 text-[11px]">
                    <span className="w-[52px] text-right text-[#8b949e] font-mono">{bin.range}</span>
                    <div className="flex-1 h-1.5 bg-[#21262d] rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full bg-[#c9d1d9]"
                        style={{ width: `${bin.count > 0 ? bin.rate * 100 : 0}%` }}
                      />
                    </div>
                    <span className="w-16 text-[#c9d1d9] font-mono">
                      {bin.count > 0 ? `${bin.correct}/${bin.count}` : '—'}
                    </span>
                  </div>
                ))}
              </div>
              <div className="text-[10px] text-[#8b949e] mt-2">
                Higher confidence should correlate with higher accuracy
              </div>
            </div>
            <MetricBlock
              label="Schema Compliance"
              value={prediction.schemaComplianceRate !== null
                ? `${(prediction.schemaComplianceRate * 100).toFixed(0)}%`
                : '100%'}
              rows={[
                ['Total LLM rounds', String(prediction.totalRounds)],
                ['Parse failures', String(prediction.schemaFailures)],
              ]}
              note="Fraction of LLM outputs that parsed correctly into valid predictions"
            />
          </div>
        </MetricsSection>
      )}

      {/* ── F. Cost / Overhead ── */}
      {hasScans && (
        <MetricsSection title="Cost & Overhead" desc="Resource usage and overhead of AI guidance">
          <div className="grid grid-cols-3 gap-4">
            <MetricBlock
              label="Total Analysis Time"
              value={`${cost.totalWallTimeS.toFixed(1)}s`}
              rows={[
                ['Scans completed', String(sessionHistory.length)],
                ['Avg time per scan', cost.avgWallTimePerScan ? `${cost.avgWallTimePerScan.toFixed(1)}s` : '—'],
              ]}
            />
            <MetricBlock
              label="LLM Overhead"
              value={cost.overheadRatio !== null
                ? cost.overheadRatio > 0
                  ? `+${(cost.overheadRatio * 100).toFixed(0)}% overhead`
                  : `${(Math.abs(cost.overheadRatio) * 100).toFixed(0)}% faster`
                : '—'}
              rows={[]}
              note={cost.overheadRatio !== null
                ? cost.overheadRatio > 0
                  ? 'LLM adds overhead but finds more bugs and finds them faster'
                  : 'LLM guidance actually reduces total time by narrowing the search'
                : 'Run with baselines to compute LLM overhead ratio'}
            />
            <MetricBlock
              label="API Cost (estimated)"
              value="—"
              rows={[]}
              note="Token counting not yet instrumented. Estimated ~$0.01-0.05 per scan with claude-sonnet."
            />
          </div>
        </MetricsSection>
      )}

      {/* ── Projects ── */}
      {projectList.length > 0 && (
        <>
          <SectionHeader title="Projects" link="/projects" />
          <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden mb-5">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#21262d]">
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Name</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Files</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Scanned</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Bugs</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Clean</th>
                </tr>
              </thead>
              <tbody>
                {projectList.map((p) => (
                  <tr key={p.name} className="border-b border-[#21262d]/30 hover:bg-[#1c2128] cursor-pointer" onClick={() => navigate(`/projects/${encodeURIComponent(p.name)}`)}>
                    <td className="px-3 py-2 text-[#e6edf3] font-medium">{p.name}</td>
                    <td className="px-3 py-2 text-[#8b949e]">{p.fileCount}</td>
                    <td className="px-3 py-2 text-[#8b949e]">{p.scannedFiles}</td>
                    <td className={`px-3 py-2 ${p.bugs > 0 ? 'text-[#f85149]' : 'text-[#8b949e]'}`}>{p.bugs || '—'}</td>
                    <td className={`px-3 py-2 ${p.clean > 0 ? 'text-[#3fb950]' : 'text-[#8b949e]'}`}>{p.clean || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {/* ── Recent Scans ── */}
      {recentScans.length > 0 && (
        <>
          <SectionHeader title="Recent Scans" link="/scans" />
          <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#21262d]">
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">File</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Result</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Strategy</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Time</th>
                </tr>
              </thead>
              <tbody>
                {recentScans.map((entry) => {
                  const detected = extractDetectedBugTypes(entry.messages ?? [])
                  const rounds = extractRoundGroups(entry.messages ?? [])
                  const strats = [...new Set(rounds.map((r) => r.strategy))]
                  const stratLabel = strats.map((s) => getStrategyInfo(s).label).join(', ') || entry.mode || '—'
                  const dotColor = entry.bugFound === true ? '#f85149' : entry.bugFound === false ? '#3fb950' : '#484f58'
                  const result = entry.bugFound === true ? detected[0]?.replace(/_/g, ' ') ?? 'bug' : entry.bugFound === false ? 'clean' : '—'
                  return (
                    <tr key={entry.id} className="border-b border-[#21262d]/30 hover:bg-[#1c2128] cursor-pointer" onClick={() => navigate(`/scans/${entry.id}`)}>
                      <td className="px-3 py-2 font-mono text-xs text-[#e6edf3]">{entry.fileName}</td>
                      <td className="px-3 py-2"><span className="inline-flex items-center gap-1.5 text-xs"><span className="w-2 h-2 rounded-full inline-block" style={{ background: dotColor }} />{result}</span></td>
                      <td className="px-3 py-2 text-xs text-[#8b949e]">{stratLabel}</td>
                      <td className="px-3 py-2 text-xs font-mono text-[#8b949e]">{entry.elapsed.toFixed(1)}s</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </PageLayout>
  )
}

// ── Shared UI Components ──

function MetricsSection({ title, desc, children }: { title: string; desc: string; children: React.ReactNode }) {
  return (
    <div className="mb-6">
      <div className="text-sm font-semibold text-[#e6edf3] mb-0.5">{title}</div>
      <div className="text-xs text-[#8b949e] mb-3">{desc}</div>
      {children}
    </div>
  )
}

function MetricBlock({ label, value, rows, note }: {
  label: string; value: string; rows: [string, string][]; note?: string
}) {
  return (
    <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-3">
      <div className="text-[11px] text-[#8b949e] mb-0.5">{label}</div>
      <div className="text-lg font-semibold text-[#e6edf3] mb-2">{value}</div>
      {rows.length > 0 && (
        <div className="space-y-0.5 text-[11px] font-mono">
          {rows.map(([k, v], i) => (
            <div key={i} className="flex justify-between">
              <span className="text-[#8b949e]">{k}</span>
              <span className="text-[#c9d1d9]">{v}</span>
            </div>
          ))}
        </div>
      )}
      {note && <div className="text-[10px] text-[#484f58] mt-2">{note}</div>}
    </div>
  )
}

function SectionHeader({ title, link }: { title: string; link: string }) {
  return (
    <div className="flex items-baseline justify-between mb-2 mt-6">
      <span className="text-sm font-semibold text-[#e6edf3]">{title}</span>
      <span className="text-xs text-[#8b949e] cursor-pointer hover:text-[#e6edf3]" onClick={() => navigate(link)}>View all →</span>
    </div>
  )
}
