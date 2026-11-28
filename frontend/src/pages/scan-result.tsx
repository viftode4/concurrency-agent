import { useMemo, useState } from 'react'
import { PageLayout } from '@/components/nav/page-layout'
import { useAppStore } from '@/stores/app-store'
import { navigate } from '@/hooks/use-hash-router'
import { useGroundTruthQuery, useSourceQuery } from '@/hooks/queries'
import { buildPlainEnglishSummary } from '@/lib/run-summary'
import { extractRoundGroups, extractPredictedBugTypes, extractDetectedBugTypes } from '@/lib/run-detail-helpers'
import { getStrategyInfo } from '@/lib/strategy-labels'
import { downloadRunJSON, downloadHTMLReport } from '@/lib/export-run'
import { METHODOLOGY_TEXT } from '@/lib/report-methodology'
import { computeScanMetrics } from '@/lib/scan-metrics'

interface Props {
  scanId: string
}

export function ScanResultPage({ scanId }: Props) {
  const entry = useAppStore((s) => s.sessionHistory.find((e) => e.id === scanId))
  const activeRun = useAppStore((s) => s.activeRun)
  const isThisScanRunning = activeRun !== null && entry?.elapsed === 0

  if (!entry) {
    return (
      <PageLayout>
        <div className="text-sm text-[#8b949e] py-16 text-center">
          Scan not found. It may have expired.
          <br />
          <button onClick={() => navigate('/scans')} className="text-[#e6edf3] underline mt-2">Back to scans</button>
        </div>
      </PageLayout>
    )
  }

  return (
    <PageLayout>
      <Breadcrumb fileName={entry.fileName} />
      {isThisScanRunning ? (
        <LiveScanProgress entry={entry} activeRun={activeRun} />
      ) : (
        <ScanReport entry={entry} />
      )}
    </PageLayout>
  )
}

function LiveScanProgress({
  entry,
  activeRun,
}: {
  entry: NonNullable<ReturnType<typeof useAppStore.getState>['sessionHistory'][0]>
  activeRun: NonNullable<ReturnType<typeof useAppStore.getState>['activeRun']>
}) {
  const messages = activeRun.messages
  const roundGroups = extractRoundGroups(messages)
  const { step, currentRound, totalRounds } = activeRun

  const stepLabel = step === 'init' ? 'Initializing pipeline...'
    : step === 'llm' ? 'Querying LLM for prediction...'
      : step === 'execution' ? 'Running verification tools...'
        : step === 'result' ? 'Processing results...'
          : 'Starting...'

  const elapsed = ((Date.now() - activeRun.startTime) / 1000).toFixed(1)

  return (
    <div className="space-y-4">
      {/* Running header */}
      <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-4">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-4 h-4 border-2 border-[#21262d] border-t-[#e6edf3] rounded-full animate-spin" />
          <span className="text-base font-semibold text-[#e6edf3]">Scanning {entry.fileName}</span>
          <span className="ml-auto text-xs font-mono text-[#8b949e]">{elapsed}s</span>
        </div>

        {/* Progress bar */}
        <div className="flex items-center gap-3 mb-3">
          {totalRounds > 0 && (
            <span className="text-xs font-mono text-[#8b949e]">Round {currentRound}/{totalRounds}</span>
          )}
          <span className="text-xs text-[#8b949e]">{stepLabel}</span>
        </div>

        {/* Step indicators */}
        <div className="flex gap-1">
          {['init', 'llm', 'execution', 'result'].map((s, i) => {
            const stepIdx = ['init', 'llm', 'execution', 'result'].indexOf(step)
            const isComplete = i < stepIdx
            const isCurrent = i === stepIdx
            return (
              <div
                key={s}
                className={`flex-1 h-1 rounded-full ${
                  isComplete ? 'bg-[#3fb950]'
                    : isCurrent ? 'bg-[#e6edf3] animate-pulse'
                      : 'bg-[#21262d]'
                }`}
              />
            )
          })}
        </div>
      </div>

      {/* Live message feed */}
      <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
        <div className="px-3 py-2 border-b border-[#21262d] text-[11px] text-[#8b949e] font-medium">
          Live Output ({messages.length} messages)
        </div>
        <div className="max-h-[400px] overflow-y-auto p-3 space-y-0.5">
          {messages.map((msg, i) => {
            const color = msg.type === 'bug_found' ? '#f85149'
              : msg.type === 'prediction' || msg.type === 'prob_prediction' ? '#c9d1d9'
                : msg.type === 'round' ? '#e6edf3'
                  : msg.type === 'error' ? '#f85149'
                    : '#484f58'
            return (
              <div key={i} className="flex gap-2 text-[11px] font-mono">
                <span className="text-[#484f58] w-6 text-right shrink-0">{i + 1}</span>
                <span className="uppercase w-[60px] shrink-0 font-semibold" style={{ color }}>{msg.type}</span>
                <span className="text-[#8b949e] truncate">
                  {'data' in msg && typeof msg.data === 'string' ? msg.data.slice(0, 150) : ''}
                </span>
              </div>
            )
          })}
          {messages.length === 0 && (
            <div className="text-xs text-[#484f58] text-center py-4">Waiting for output...</div>
          )}
        </div>
      </div>

      {/* Completed rounds so far */}
      {roundGroups.length > 0 && (
        <div>
          <div className="text-sm font-semibold text-[#e6edf3] mb-2">Completed Rounds</div>
          <div className="space-y-2">
            {roundGroups.map((rg) => (
              <div key={`${rg.strategy}-${rg.round}`} className="bg-[#161b22] border border-[#21262d] rounded-lg p-3">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-semibold text-[#e6edf3]">Round {rg.round}/{rg.total}</span>
                  {rg.bugFound && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#f8514915] text-[#f85149]">bug found</span>
                  )}
                  {rg.noBug && !rg.bugFound && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#3fb95015] text-[#3fb950]">clean</span>
                  )}
                </div>
                <div className="text-xs text-[#8b949e]">
                  {getStrategyInfo(rg.strategy).label}
                  {rg.prediction && ` · ${Math.round(rg.prediction.confidence * 100)}% confidence`}
                  {rg.hints.length > 0 && ` · ${rg.hints.length} hints`}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function Breadcrumb({ fileName }: { fileName: string }) {
  return (
    <div className="text-xs text-[#8b949e] mb-3">
      <span className="cursor-pointer hover:text-[#e6edf3]" onClick={() => navigate('/scans')}>Scans</span>
      {' / '}
      <span className="text-[#e6edf3]">{fileName}</span>
    </div>
  )
}

function ScanReport({ entry }: { entry: NonNullable<ReturnType<typeof useAppStore.getState>['sessionHistory'][0]> }) {
  const messages = useMemo(() => entry.messages ?? [], [entry.messages])
  const roundGroups = useMemo(() => extractRoundGroups(messages), [messages])
  const predictedTypes = useMemo(() => extractPredictedBugTypes(messages), [messages])
  const detectedTypes = useMemo(() => extractDetectedBugTypes(messages), [messages])
  const { data: groundTruth } = useGroundTruthQuery(entry.path)
  const { data: fetchedSource } = useSourceQuery(entry.source ? null : entry.path)
  const source = entry.source || fetchedSource?.source || ''
  const expectedTypes = groundTruth?.known_bug_types ?? []

  const summary = useMemo(() => buildPlainEnglishSummary(entry, messages), [entry, messages])
  const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
  const strategyLabel = strategies.map((s) => getStrategyInfo(s).label).join(', ')
  const bugRound = roundGroups.find((r) => r.bugFound !== null)

  const metrics = useMemo(() => computeScanMetrics(entry), [entry])

  const passResults = entry.result?.pass_results ?? []
  const baselineResults = entry.result?.baseline_results ?? []

  const dotColor = entry.bugFound === true ? '#f85149' : entry.bugFound === false ? '#3fb950' : '#484f58'
  const bugTypeLabel = detectedTypes[0]?.replace(/_/g, ' ') ?? (entry.bugFound === false ? 'clean' : 'inconclusive')

  return (
    <div className="space-y-5">
      {/* Verdict */}
      <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-4">
        <div className="flex items-center gap-2.5 mb-2">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: dotColor }} />
          <span className="text-base font-semibold text-[#e6edf3]">{bugTypeLabel}</span>
          <span className="text-sm font-mono text-[#8b949e]">{entry.fileName}</span>
          <span className="ml-auto text-xs text-[#484f58]">
            {new Date(entry.timestamp).toLocaleString()}
          </span>
        </div>
        <p className="text-[13px] text-[#8b949e] leading-relaxed">{summary}</p>
        {/* Action buttons */}
        <div className="flex gap-2 mt-3">
          <button onClick={() => downloadHTMLReport(entry, messages, expectedTypes)} className="text-xs px-2.5 py-1 border border-[#21262d] rounded text-[#c9d1d9] hover:border-[#30363d]">Download Report</button>
          <button onClick={() => downloadRunJSON(entry)} className="text-xs px-2.5 py-1 border border-[#21262d] rounded text-[#c9d1d9] hover:border-[#30363d]">Raw JSON</button>
        </div>
      </div>

      {/* Bug Analysis — was the right bug found with the right tool? */}
      <Section title="Bug Analysis" desc="Did the system find the expected bug? Was this the right strategy?">
        <BugAnalysis
          expectedTypes={expectedTypes}
          predictedTypes={predictedTypes}
          detectedTypes={detectedTypes}
          strategy={entry.mode ?? ''}
          bugFound={entry.bugFound}
        />
      </Section>

      {/* AI Impact — all metrics */}
      <Section title="AI Impact" desc="How much did LLM guidance help compared to blind testing?">
        <div className="grid grid-cols-2 gap-3">
          {/* B1: Schedules to first bug */}
          <MetricCard
            label="First Bug Found After (B1)"
            value={metrics.llmSchedules !== null ? `${metrics.llmSchedules} schedules` : '—'}
            explain={metrics.randomSchedules !== null
              ? `LLM: ${metrics.llmSchedules} schedules vs Baseline: ${metrics.randomSchedules} schedules${metrics.scheduleReduction ? ` — ${metrics.scheduleReduction}` : ''}`
              : 'Enable baselines to compare'}
          />
          {/* B2: Rounds to detection */}
          <MetricCard
            label="Rounds to Detection (B2)"
            value={metrics.llmRound !== null ? `Round ${metrics.llmRound}` : '—'}
            explain={metrics.llmRound !== null
              ? `Bug found on round ${metrics.llmRound}. LLM feedback loop converged quickly.`
              : 'No bug found by LLM in this scan'}
          />
          {/* B3: Wall clock time */}
          <MetricCard
            label="Wall Clock Time (B3)"
            value={`${metrics.llmTimeS.toFixed(1)}s`}
            explain={metrics.randomTimeS !== null
              ? `Random: ${metrics.randomTimeS.toFixed(1)}s${metrics.timeSpeedup ? ` — LLM is ${metrics.timeSpeedup}` : ''}`
              : 'Includes LLM API call time (~1-2s per round)'}
          />
          {/* B4: Schedule space reduction */}
          <MetricCard
            label="Schedule Reduction Factor (B4)"
            value={metrics.scheduleReduction ?? '—'}
            explain={metrics.llmSchedules !== null && metrics.randomSchedules !== null
              ? `LLM narrowed search from ${metrics.randomSchedules} to ${metrics.llmSchedules} schedules`
              : 'Run with baselines to compute reduction factor'}
          />
          {/* C1: Type prediction accuracy */}
          <MetricCard
            label="Bug Type Prediction (C1)"
            value={
              metrics.predictedTypes.length > 0 && metrics.detectedTypes.length > 0
                ? metrics.typeMatch ? 'Correct type' : 'Wrong type predicted'
                : metrics.predictedTypes.length > 0 ? 'Not confirmed' : 'No prediction'
            }
            explain={
              metrics.predictedTypes.length > 0
                ? `Predicted: ${metrics.predictedTypes.join(', ')}. Detected: ${metrics.detectedTypes.join(', ') || 'none'}`
                : 'LLM did not make a bug type prediction'
            }
          />
          {/* C2: Confidence */}
          <MetricCard
            label="LLM Confidence (C2)"
            value={metrics.confidence !== null ? `${Math.round(metrics.confidence * 100)}%` : '—'}
            explain={metrics.confidence !== null
              ? `LLM self-assessed ${Math.round(metrics.confidence * 100)}% probability of finding this bug type. ${metrics.typeMatch ? 'Prediction was correct.' : metrics.detectedTypes.length > 0 ? 'Prediction was incorrect.' : 'Bug not confirmed.'}`
              : 'No confidence score available'}
          />
          {/* F4: Overhead ratio */}
          {metrics.randomTimeS !== null && metrics.randomTimeS > 0 && (
            <MetricCard
              label="Overhead Ratio (F4)"
              value={metrics.llmTimeS <= metrics.randomTimeS
                ? `${((1 - metrics.llmTimeS / metrics.randomTimeS) * 100).toFixed(0)}% faster`
                : `+${((metrics.llmTimeS / metrics.randomTimeS - 1) * 100).toFixed(0)}% overhead`}
              explain={`LLM: ${metrics.llmTimeS.toFixed(1)}s vs Baseline: ${metrics.randomTimeS.toFixed(1)}s`}
            />
          )}
          {/* A5: Hit rate (if available from result data) */}
          {passResults[0] && passResults[0].bugs_found > 0 && (
            <MetricCard
              label="Bug Hit Rate (A5)"
              value={`${passResults[0].bugs_found} bug${passResults[0].bugs_found !== 1 ? 's' : ''} in ${passResults[0].total_executions ?? passResults[0].total_schedules} runs`}
              explain={(() => {
                const denom = passResults[0].total_executions ?? passResults[0].total_schedules
                const rate = denom > 0 ? Math.min(passResults[0].bugs_found / denom, 1) * 100 : 0
                return `${rate.toFixed(0)}% of executions triggered the bug`
              })()}
            />
          )}
          {/* Type match rates */}
          {passResults[0] && passResults[0].bugs_found > 0 && (passResults[0].type_match_rate != null || passResults[0].strict_type_match_rate != null) && (
            <MetricCard
              label="Type Match Rate"
              value={`${Math.round((passResults[0].strict_type_match_rate ?? 0) * 100)}% strict / ${Math.round((passResults[0].type_match_rate ?? 0) * 100)}% hierarchy`}
              explain="Strict: exact type equality. Hierarchy: allows semantic matches (e.g. atomicity_violation detected as data_race)"
            />
          )}
          {/* Total executions */}
          {passResults[0] && passResults[0].total_executions != null && passResults[0].total_executions > 0 && (
            <MetricCard
              label="Total Executions"
              value={`${passResults[0].total_executions} runs`}
              explain={`Actual program executions (not schedule count). ${baselineResults[0]?.total_executions ? `Baseline: ${baselineResults[0].total_executions} runs` : ''}`}
            />
          )}
          {/* Prefix vs Fallback */}
          {passResults[0] && (passResults[0].bugs_in_prefix != null || passResults[0].bugs_in_fallback != null) && (passResults[0].bugs_in_prefix || passResults[0].bugs_in_fallback) ? (
            <MetricCard
              label="Prefix vs Fallback"
              value={`${passResults[0].bugs_in_prefix ?? 0} prefix / ${passResults[0].bugs_in_fallback ?? 0} fallback`}
              explain="Prefix: bugs triggered by LLM-generated schedule steps. Fallback: bugs during FIFO ordering after schedule exhausted."
            />
          ) : null}
          {/* Rounds Used / Adaptive Stop */}
          {passResults[0]?.rounds_used != null && passResults[0]?.rounds_available != null && (
            <MetricCard
              label="Rounds Used"
              value={`${passResults[0].rounds_used}/${passResults[0].rounds_available}${passResults[0].adaptive_stopped ? ' (early stop)' : ''}`}
              explain={passResults[0].adaptive_stopped
                ? 'Adaptive controller stopped early after consecutive dry rounds. Baselines always run full budget.'
                : `Used ${passResults[0].rounds_used} of ${passResults[0].rounds_available} available rounds.`}
            />
          )}
          {/* Triage Hint */}
          {passResults[0]?.triage_enabled && (
            <MetricCard
              label="Triage Hint"
              value={passResults[0].triage_bug_type ?? 'none'}
              explain="LLM pre-classified bug type before analysis. This hint is fed to the LLM but not to baselines."
            />
          )}
          {/* Schema Normalization */}
          {passResults[0]?.llm_normalization_fixes != null && passResults[0].llm_normalization_fixes > 0 && (
            <MetricCard
              label="Schema Normalizations"
              value={`${passResults[0].llm_normalization_fixes} fixes`}
              explain="Field aliases and format corrections auto-applied to LLM output. High counts may indicate the LLM struggles with the expected schema."
            />
          )}
        </div>
      </Section>

      {/* Strategy Comparison */}
      {(passResults.length > 0 || baselineResults.length > 0) && (
        <Section title="Strategy Comparison" desc="Results across all strategies used in this scan">
          <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#21262d]">
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Strategy</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Bug found?</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Sched</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Execs</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">1st Round</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">T2Bug</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Time</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Rounds</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Retries</th>
                  <th className="text-right px-3 py-2 text-[11px] text-[#8b949e] font-medium">Pfx/Fbk</th>
                  <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Triage</th>
                </tr>
              </thead>
              <tbody>
                {[...passResults, ...baselineResults].map((r, i) => {
                  const info = getStrategyInfo(r.strategy)
                  const found = r.bugs_found > 0
                  const execs = r.total_executions ?? '-'
                  const rnd = r.first_bug_round ?? '-'
                  const t2b = r.time_to_first_bug_s != null ? `${r.time_to_first_bug_s.toFixed(1)}s` : '-'
                  const retries = r.llm_retry_attempts ?? '-'
                  const pfxFbk = (r.bugs_in_prefix || r.bugs_in_fallback)
                    ? `${r.bugs_in_prefix ?? 0}/${r.bugs_in_fallback ?? 0}`
                    : '-'
                  const rnds = r.rounds_used != null && r.rounds_available != null
                    ? `${r.rounds_used}/${r.rounds_available}${r.adaptive_stopped ? '*' : ''}`
                    : '-'
                  return (
                    <tr key={i} className="border-b border-[#21262d]/30">
                      <td className="px-3 py-2 text-[#e6edf3]">{info.label}</td>
                      <td className={`px-3 py-2 ${found ? 'text-[#f85149]' : 'text-[#3fb950]'}`}>
                        {found ? `Yes (${r.bugs_found})` : 'No'}
                      </td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{r.total_schedules}</td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{execs}</td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{rnd}</td>
                      <td className="px-3 py-2 text-right font-mono text-[#8b949e]">{t2b}</td>
                      <td className="px-3 py-2 text-right font-mono text-[#8b949e]">{r.wall_time_s.toFixed(1)}s</td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{rnds}</td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{retries}</td>
                      <td className="px-3 py-2 text-right text-[#8b949e]">{pfxFbk}</td>
                      <td className="px-3 py-2 text-[#8b949e]">
                        {r.triage_bug_type ? (
                          <span className="px-1 py-0.5 rounded text-[9px] bg-purple-500/20 text-purple-400">{r.triage_bug_type}</span>
                        ) : '-'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {/* Evidence Chain */}
      <Section title="Evidence Chain" desc="Step by step: what the system did and what it found">
        <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-4 space-y-4">
          {/* Step 1: LLM Prediction */}
          <EvidenceStep num={1} title="LLM analyzed the source code">
            {predictedTypes.length > 0 ? (
              <p>Predicted bug type: <strong className="text-[#e6edf3]">{predictedTypes.join(', ')}</strong>
                {bugRound?.prediction && ` with ${Math.round(bugRound.prediction.confidence * 100)}% confidence`}
              </p>
            ) : (
              <p>No bug type prediction was made.</p>
            )}
            {bugRound?.prediction?.data && (
              <blockquote className="mt-2 pl-3 border-l-2 border-[#30363d] text-[12px] italic text-[#8b949e] leading-relaxed">
                {bugRound.prediction.data.slice(0, 500)}
              </blockquote>
            )}
          </EvidenceStep>

          {/* Step 2: Instrumentation */}
          <EvidenceStep num={2} title="System instrumented the code">
            <p>Strategy: <strong className="text-[#e6edf3]">{strategyLabel || entry.mode || 'unknown'}</strong></p>
            {bugRound && bugRound.hints.length > 0 && (
              <p className="mt-1">
                {bugRound.hints.length} delay hint{bugRound.hints.length !== 1 ? 's' : ''} injected at line{bugRound.hints.length !== 1 ? 's' : ''}{' '}
                {bugRound.hints.map((h) => h.line).join(', ')}
              </p>
            )}
            {bugRound && bugRound.steps.length > 0 && (
              <p className="mt-1">{bugRound.steps.length} deterministic schedule step{bugRound.steps.length !== 1 ? 's' : ''}</p>
            )}
          </EvidenceStep>

          {/* Step 3: Tool Output */}
          <EvidenceStep num={3} title="Verification tool output">
            {entry.bugFound === true ? (
              <>
                <p>Bug <strong className="text-[#f85149]">confirmed</strong> by {strategyLabel}.</p>
                {bugRound?.bugFound?.data && (
                  <pre className="mt-2 p-2.5 bg-[#0f1115] rounded text-[11px] font-mono text-[#8b949e] leading-relaxed whitespace-pre-wrap max-h-[120px] overflow-y-auto">
                    {bugRound.bugFound.data.slice(0, 800)}
                  </pre>
                )}
              </>
            ) : entry.bugFound === false ? (
              <p>No bugs detected across {roundGroups.length} round{roundGroups.length !== 1 ? 's' : ''}.</p>
            ) : (
              <p>Analysis was inconclusive.</p>
            )}
          </EvidenceStep>

          {/* Step 4: Ground Truth */}
          <EvidenceStep num={4} title="Ground truth validation">
            {expectedTypes.length > 0 ? (
              <>
                <p>Expected: <strong className="text-[#e6edf3]">{expectedTypes.join(', ')}</strong></p>
                {groundTruth?.explanation && (
                  <p className="text-[12px] text-[#8b949e] italic mt-0.5">{groundTruth.explanation}</p>
                )}
                <p className="mt-1">Detected: <strong className="text-[#e6edf3]">{detectedTypes.join(', ') || 'none'}</strong></p>
                {detectedTypes.length > 0 && detectedTypes.some((d) => expectedTypes.includes(d)) ? (
                  <p className="mt-1 text-[#3fb950] font-medium">Match — detected type matches ground truth</p>
                ) : detectedTypes.length > 0 ? (
                  <p className="mt-1 text-[#f85149] font-medium">Mismatch — detected type differs from expected</p>
                ) : (
                  <p className="mt-1 text-[#8b949e]">Bug not detected in this scan</p>
                )}
              </>
            ) : (
              <p>No ground truth available for this benchmark.</p>
            )}
          </EvidenceStep>
        </div>
      </Section>

      {/* Source Code — Original vs LLM Modified */}
      {source && (
        <SourceCodeComparison
          source={source}
          fileName={entry.fileName}
          roundGroups={roundGroups}
          bugRound={bugRound ?? null}
        />
      )}

      {/* Round Timeline */}
      {roundGroups.length > 0 && (
        <Section title="Round Timeline" desc="What happened in each feedback round">
          <div className="space-y-2">
            {roundGroups.map((rg) => (
              <div key={`${rg.strategy}-${rg.round}`} className="bg-[#161b22] border border-[#21262d] rounded-lg p-3">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-semibold text-[#e6edf3]">Round {rg.round}/{rg.total}</span>
                  {rg.bugFound && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#f8514915] text-[#f85149]">bug found</span>
                  )}
                  {rg.noBug && !rg.bugFound && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#3fb95015] text-[#3fb950]">clean</span>
                  )}
                </div>
                <div className="text-xs text-[#8b949e]">
                  {getStrategyInfo(rg.strategy).label}
                  {rg.prediction && ` · ${Math.round(rg.prediction.confidence * 100)}% confidence`}
                  {rg.hints.length > 0 && ` · ${rg.hints.length} hints`}
                  {rg.steps.length > 0 && ` · ${rg.steps.length} steps`}
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* Methodology */}
      <Section title="How this scan worked">
        <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-4 text-[12px] text-[#8b949e] leading-relaxed whitespace-pre-line">
          {METHODOLOGY_TEXT}
        </div>
      </Section>
    </div>
  )
}

// Strategy recommendations per bug type
const STRATEGY_FOR_BUG: Record<string, { best: string[]; why: string }> = {
  data_race: {
    best: ['tsan', 'unified'],
    why: 'Data races are best detected by ThreadSanitizer (TSan) which uses shadow memory to track concurrent accesses. TSan can detect races that controlled scheduling might miss because it monitors actual memory operations.',
  },
  atomicity_violation: {
    best: ['controlled', 'unified'],
    why: 'Atomicity violations require specific thread interleavings to trigger. The controlled scheduler can enforce exact thread orderings predicted by the LLM, making it more reliable for these bugs.',
  },
  order_violation: {
    best: ['controlled', 'unified'],
    why: 'Order violations depend on specific execution sequences. Controlled scheduling deterministically reproduces the problematic ordering that the LLM identifies.',
  },
  deadlock: {
    best: ['controlled', 'unified', 'tsan'],
    why: 'Deadlocks can be found by both controlled scheduling (by enforcing lock acquisition orders) and TSan (which detects lock-order inversions). Controlled scheduling is more reliable for complex deadlocks.',
  },
  weak_memory: {
    best: ['genmc', 'nidhugg'],
    why: 'Weak memory bugs can ONLY be found by model checkers (GenMC, Nidhugg) that understand hardware memory models (TSO, RC11). TSan and controlled scheduling cannot detect these — they assume sequential consistency.',
  },
  assertion_violation: {
    best: ['genmc', 'controlled', 'tsan'],
    why: 'Assertion violations can be triggered by various concurrency issues. GenMC provides exhaustive exploration, while controlled scheduling and TSan can catch specific triggering interleavings.',
  },
}

function BugAnalysis({
  expectedTypes,
  predictedTypes,
  detectedTypes,
  strategy,
  bugFound,
}: {
  expectedTypes: string[]
  predictedTypes: string[]
  detectedTypes: string[]
  strategy: string
  bugFound: boolean | null
}) {
  const hasGroundTruth = expectedTypes.length > 0

  // Was the right bug found?
  const expectedMatch = hasGroundTruth && detectedTypes.length > 0
    && detectedTypes.some((d) => expectedTypes.includes(d))
  const predictedMatch = predictedTypes.length > 0 && detectedTypes.length > 0
    && detectedTypes.some((d) => predictedTypes.includes(d))
  const predictedExpected = hasGroundTruth && predictedTypes.length > 0
    && predictedTypes.some((p) => expectedTypes.includes(p))

  // Is this the right strategy for the expected bug?
  const primaryExpected = expectedTypes[0] ?? ''
  const recommended = STRATEGY_FOR_BUG[primaryExpected]
  const usedRightStrategy = recommended?.best.some((s) => strategy.includes(s)) ?? false

  return (
    <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-4 space-y-4">

      {/* Ground truth comparison */}
      <div>
        <div className="text-xs font-semibold text-[#e6edf3] mb-2">Ground Truth vs Results</div>
        <div className="grid grid-cols-3 gap-3">
          <div className="bg-[#0f1115] rounded-lg p-3">
            <div className="text-[10px] text-[#8b949e] mb-1">Expected (ground truth)</div>
            <div className="text-sm text-[#e6edf3]">
              {hasGroundTruth ? expectedTypes.map((t) => t.replace(/_/g, ' ')).join(', ') : 'No ground truth available'}
            </div>
          </div>
          <div className="bg-[#0f1115] rounded-lg p-3">
            <div className="text-[10px] text-[#8b949e] mb-1">LLM predicted</div>
            <div className="text-sm text-[#e6edf3]">
              {predictedTypes.length > 0 ? predictedTypes.map((t) => t.replace(/_/g, ' ')).join(', ') : 'No prediction'}
            </div>
          </div>
          <div className="bg-[#0f1115] rounded-lg p-3">
            <div className="text-[10px] text-[#8b949e] mb-1">Tool detected</div>
            <div className="text-sm text-[#e6edf3]">
              {detectedTypes.length > 0 ? detectedTypes.map((t) => t.replace(/_/g, ' ')).join(', ') : bugFound === false ? 'Clean' : 'Nothing detected'}
            </div>
          </div>
        </div>
      </div>

      {/* Verdict badges */}
      <div className="flex flex-wrap gap-2">
        {hasGroundTruth && bugFound === true && (
          <span className={`text-[11px] px-2 py-0.5 rounded font-semibold ${
            expectedMatch ? 'bg-[#3fb95015] text-[#3fb950]' : 'bg-[#f8514915] text-[#f85149]'
          }`}>
            {expectedMatch ? 'Correct bug type found' : `Wrong type — expected ${expectedTypes[0]?.replace(/_/g, ' ')}, found ${detectedTypes[0]?.replace(/_/g, ' ')}`}
          </span>
        )}
        {hasGroundTruth && bugFound === false && (
          <span className="text-[11px] px-2 py-0.5 rounded font-semibold bg-[#f8514915] text-[#f85149]">
            Bug missed — expected {expectedTypes[0]?.replace(/_/g, ' ')} but nothing was detected
          </span>
        )}
        {!hasGroundTruth && bugFound === true && (
          <span className="text-[11px] px-2 py-0.5 rounded font-semibold bg-[#8b949e15] text-[#8b949e]">
            No ground truth — cannot verify if this is the expected bug
          </span>
        )}
        {predictedTypes.length > 0 && (
          <span className={`text-[11px] px-2 py-0.5 rounded font-semibold ${
            predictedMatch ? 'bg-[#3fb95015] text-[#3fb950]' : predictedExpected ? 'bg-[#3fb95015] text-[#3fb950]' : 'bg-[#d2992215] text-[#d29922]'
          }`}>
            LLM prediction {predictedMatch ? 'confirmed by tool' : predictedExpected ? 'matches ground truth' : 'not confirmed'}
          </span>
        )}
      </div>

      {/* Strategy analysis */}
      {hasGroundTruth && recommended && (
        <div>
          <div className="text-xs font-semibold text-[#e6edf3] mb-2">Was this the right strategy?</div>
          <div className="bg-[#0f1115] rounded-lg p-3 space-y-2">
            <div className="flex items-center gap-2">
              <span className={`text-[11px] px-2 py-0.5 rounded font-semibold ${
                usedRightStrategy ? 'bg-[#3fb95015] text-[#3fb950]' : 'bg-[#d2992215] text-[#d29922]'
              }`}>
                {usedRightStrategy ? 'Good choice' : 'Consider alternatives'}
              </span>
              <span className="text-xs text-[#8b949e]">
                Used: <strong className="text-[#e6edf3]">{strategy || 'unknown'}</strong>
                {' · '}Recommended for {primaryExpected.replace(/_/g, ' ')}: <strong className="text-[#e6edf3]">{recommended.best.join(', ')}</strong>
              </span>
            </div>
            <div className="text-[11px] text-[#8b949e] leading-relaxed">
              {recommended.why}
            </div>
            {!usedRightStrategy && bugFound !== true && (
              <div className="text-[11px] text-[#d29922] mt-1 font-medium">
                Try running with {recommended.best[0]} — it may be more effective for this bug type.
              </div>
            )}
          </div>
        </div>
      )}

      {/* What if no ground truth? */}
      {!hasGroundTruth && (
        <div className="text-[11px] text-[#484f58] italic">
          No ground truth metadata available for this file. Add a .truth.json sidecar file to enable bug type validation and strategy recommendations.
        </div>
      )}
    </div>
  )
}

function SourceCodeComparison({
  source,
  fileName,
  roundGroups,
  bugRound,
}: {
  source: string
  fileName: string
  roundGroups: ReturnType<typeof extractRoundGroups>
  bugRound: ReturnType<typeof extractRoundGroups>[0] | null
}) {
  const [tab, setTab] = useState<'original' | 'modified'>('modified')
  const lines = source.split('\n')

  // Collect all hints across all rounds
  const allHints = roundGroups.flatMap((rg) => rg.hints)
  // Collect all steps (controlled scheduler)
  const allSteps = roundGroups.flatMap((rg) => rg.steps)
  const hasModifications = allHints.length > 0 || allSteps.length > 0

  // Build a map of line -> hints for that line
  const hintsByLine = new Map<number, typeof allHints>()
  for (const hint of allHints) {
    const existing = hintsByLine.get(hint.line) ?? []
    hintsByLine.set(hint.line, [...existing, hint])
  }

  // Bug-related lines from sanitizer output
  const bugLines = new Set<number>()
  if (bugRound?.bugFound?.data) {
    const lineMatches = bugRound.bugFound.data.matchAll(/:(\d+)/g)
    for (const m of lineMatches) {
      const n = parseInt(m[1])
      if (n > 0 && n <= lines.length) bugLines.add(n)
    }
  }

  const lineCount = lines.length

  return (
    <Section
      title="Source Code"
      desc={`${fileName} — ${lineCount} lines${hasModifications ? ` · ${allHints.length} injection points` : ''}`}
    >
      {/* Tab bar */}
      {hasModifications && (
        <div className="flex gap-0 mb-2 border border-[#21262d] rounded-md overflow-hidden w-fit">
          <button
            onClick={() => setTab('original')}
            className={`px-3 py-1.5 text-[11px] font-semibold transition-colors ${
              tab === 'original'
                ? 'bg-[#e6edf3] text-[#0f1115]'
                : 'bg-[#0f1115] text-[#8b949e] hover:text-[#c9d1d9]'
            }`}
          >
            Original
          </button>
          <button
            onClick={() => setTab('modified')}
            className={`px-3 py-1.5 text-[11px] font-semibold transition-colors ${
              tab === 'modified'
                ? 'bg-[#e6edf3] text-[#0f1115]'
                : 'bg-[#0f1115] text-[#8b949e] hover:text-[#c9d1d9]'
            }`}
          >
            LLM Modified {allHints.length > 0 && `(${allHints.length} injections)`}
          </button>
        </div>
      )}

      <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
        <pre className="p-3 text-[12px] font-mono leading-[1.7] text-[#c9d1d9] overflow-x-auto max-h-[500px] overflow-y-auto">
          {lines.map((line, i) => {
            const lineNum = i + 1
            const lineHints = hintsByLine.get(lineNum) ?? []
            const isBugLine = bugLines.has(lineNum)
            const hasHint = lineHints.length > 0

            return (
              <div key={i}>
                {/* Show injected code BEFORE the target line (in modified view) */}
                {tab === 'modified' && lineHints.map((hint, hi) => (
                  <div key={`inj-${hi}`} className="flex bg-[#2ea04320] border-l-2 border-[#3fb950]">
                    <span className="w-8 text-right pr-3 text-[#3fb950] select-none shrink-0 text-[10px]">+</span>
                    <span className="text-[#3fb950]">
                      {hint.action === 'yield'
                        ? `    sched_yield();  /* LLM: ${hint.reasoning.slice(0, 60)} */`
                        : `    usleep(100);  /* LLM: ${hint.reasoning.slice(0, 60)} */`}
                    </span>
                  </div>
                ))}
                {/* Original line */}
                <div className={`flex ${
                  isBugLine
                    ? 'bg-[#f8514915] border-l-2 border-[#f85149]'
                    : hasHint && tab === 'modified'
                      ? 'bg-[#d2992210] border-l-2 border-[#d29922]'
                      : ''
                }`}>
                  <span className="w-8 text-right pr-3 text-[#484f58] select-none shrink-0">{lineNum}</span>
                  <span>{line}</span>
                  {hasHint && tab === 'modified' && (
                    <span className="ml-4 text-[10px] text-[#d29922] opacity-75">
                      ← {lineHints.length > 1 ? `${lineHints.length} injections` : lineHints[0].action}
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </pre>
      </div>

      {/* Controlled scheduler steps */}
      {allSteps.length > 0 && (
        <div className="mt-2 bg-[#161b22] border border-[#21262d] rounded-lg p-3">
          <div className="text-[11px] font-semibold text-[#e6edf3] mb-2">
            Controlled Schedule ({allSteps.length} steps)
          </div>
          <div className="flex flex-wrap gap-1">
            {allSteps.map((step, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-mono bg-[#0f1115] border border-[#21262d] text-[#c9d1d9]"
                title={step.reasoning}
              >
                <span className="text-[#8b949e]">T{step.thread_id}</span>
                <span className="text-[#484f58]">{step.operation}</span>
              </span>
            ))}
          </div>
        </div>
      )}
    </Section>
  )
}

function Section({ title, desc, children }: { title: string; desc?: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-sm font-semibold text-[#e6edf3] mb-1">{title}</div>
      {desc && <div className="text-xs text-[#8b949e] mb-2">{desc}</div>}
      {children}
    </div>
  )
}

function MetricCard({ label, value, explain }: { label: string; value: string; explain: string }) {
  return (
    <div className="bg-[#161b22] border border-[#21262d] rounded-lg p-3">
      <div className="text-[11px] text-[#8b949e] mb-0.5">{label}</div>
      <div className="text-sm font-semibold text-[#e6edf3]">{value}</div>
      <div className="text-[11px] text-[#8b949e] mt-1">{explain}</div>
    </div>
  )
}

function EvidenceStep({ num, title, children }: { num: number; title: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-3">
      <div className="w-5 h-5 rounded-full bg-[#21262d] flex items-center justify-center text-[11px] font-semibold text-[#8b949e] shrink-0 mt-0.5">
        {num}
      </div>
      <div className="flex-1">
        <div className="text-xs font-semibold text-[#e6edf3] mb-1">{title}</div>
        <div className="text-xs text-[#8b949e] leading-relaxed">{children}</div>
      </div>
    </div>
  )
}
