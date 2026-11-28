import { useMemo } from 'react'
import { ArrowUpDown, ArrowUp, ArrowDown } from 'lucide-react'
import type { SessionEntry } from '@/types/state'
import { useSortableTable } from '@/hooks/use-sortable-table'
import { getStrategyInfo } from '@/lib/strategy-labels'

interface BaselinesComparisonProps {
  entry: SessionEntry
}

interface ComparisonRow {
  strategy: string
  label: string
  isBaseline: boolean
  bugs_found: number
  total_schedules: number
  total_executions: number
  wall_time_s: number
  time_to_first_bug_s: number | null
  rounds_used: string
  triage_hint: string
}

function getLabel(strategy: string): string {
  return getStrategyInfo(strategy).label
}

type ColumnKey = keyof ComparisonRow

const COLUMNS: { key: ColumnKey; header: string; sortable: boolean; align?: string }[] = [
  { key: 'label', header: 'Strategy', sortable: true },
  { key: 'isBaseline', header: 'Type', sortable: true },
  { key: 'bugs_found', header: 'Bugs Found', sortable: true, align: 'text-right' },
  { key: 'total_schedules', header: 'Schedules', sortable: true, align: 'text-right' },
  { key: 'total_executions', header: 'Executions', sortable: true, align: 'text-right' },
  { key: 'rounds_used', header: 'Rounds', sortable: true, align: 'text-right' },
  { key: 'wall_time_s', header: 'Time', sortable: true, align: 'text-right' },
  { key: 'time_to_first_bug_s', header: 'T2Bug', sortable: true, align: 'text-right' },
  { key: 'triage_hint', header: 'Triage', sortable: true },
]

export function BaselinesComparison({ entry }: BaselinesComparisonProps) {
  const result = entry.result
  const baselineResults = result?.baseline_results
  const passResults = result?.pass_results

  const rows = useMemo<ComparisonRow[]>(() => {
    const items: ComparisonRow[] = []

    if (passResults) {
      for (const pr of passResults) {
        const rnds = pr.rounds_used != null && pr.rounds_available != null
          ? `${pr.rounds_used}/${pr.rounds_available}${pr.adaptive_stopped ? '*' : ''}`
          : '-'
        items.push({
          strategy: pr.strategy,
          label: getLabel(pr.strategy),
          isBaseline: false,
          bugs_found: pr.bugs_found,
          total_schedules: pr.total_schedules,
          total_executions: pr.total_executions ?? 0,
          wall_time_s: pr.wall_time_s,
          time_to_first_bug_s: pr.time_to_first_bug_s ?? null,
          rounds_used: rnds,
          triage_hint: pr.triage_bug_type ?? (pr.triage_enabled ? 'unknown' : '-'),
        })
      }
    }

    if (baselineResults) {
      for (const br of baselineResults) {
        items.push({
          strategy: br.strategy,
          label: getLabel(br.strategy),
          isBaseline: true,
          bugs_found: br.bugs_found,
          total_schedules: br.total_schedules,
          total_executions: br.total_executions ?? 0,
          wall_time_s: br.wall_time_s,
          time_to_first_bug_s: br.time_to_first_bug_s ?? null,
          rounds_used: '-',
          triage_hint: '-',
        })
      }
    }

    return items
  }, [passResults, baselineResults])

  const { sorted, sort, toggleSort } = useSortableTable(rows, {
    key: 'bugs_found',
    dir: 'desc',
  })

  // Find the first LLM strategy time for delta computation
  const firstLlmTime = useMemo(() => {
    const firstLlm = rows.find((r) => !r.isBaseline)
    return firstLlm?.wall_time_s ?? 0
  }, [rows])

  if (!baselineResults || baselineResults.length === 0) {
    return null
  }

  function renderSortIcon(key: ColumnKey) {
    if (sort.key !== key) {
      return <ArrowUpDown className="w-3 h-3 text-text-dim/40" />
    }
    if (sort.dir === 'asc') {
      return <ArrowUp className="w-3 h-3 text-accent" />
    }
    return <ArrowDown className="w-3 h-3 text-accent" />
  }

  return (
    <div>
      <h3 className="text-sm font-semibold text-text-primary mb-3">Baselines Comparison</h3>
      <div className="bg-bg border border-border rounded-lg p-3 overflow-x-auto">
        <table className="w-full text-[11px] font-mono">
          <thead>
            <tr className="border-b border-border">
              {COLUMNS.map((col) => (
                <th
                  key={col.key}
                  className={`px-2 py-2 font-semibold text-text-dim uppercase tracking-wider text-left ${col.align ?? ''} ${
                    col.sortable ? 'cursor-pointer hover:text-text-primary select-none' : ''
                  }`}
                  onClick={col.sortable ? () => toggleSort(col.key) : undefined}
                >
                  <span className="inline-flex items-center gap-1">
                    {col.header}
                    {col.sortable && renderSortIcon(col.key)}
                  </span>
                </th>
              ))}
              <th className="px-2 py-2 font-semibold text-text-dim uppercase tracking-wider text-right">
                Delta
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((row, idx) => {
              const delta = row.wall_time_s - firstLlmTime
              const deltaStr =
                firstLlmTime === 0
                  ? '—'
                  : row.isBaseline === false && idx === sorted.findIndex((r) => !r.isBaseline)
                    ? '—'
                    : `${delta >= 0 ? '+' : ''}${delta.toFixed(2)}s`

              return (
                <tr
                  key={idx}
                  className="border-b border-border/30 last:border-b-0 hover:bg-surface/50 transition-colors"
                >
                  <td className="px-2 py-1.5 text-text-primary font-semibold">
                    {row.label}
                  </td>
                  <td className="px-2 py-1.5">
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                        row.isBaseline
                          ? 'bg-orange-400/20 text-orange-400'
                          : 'bg-accent/20 text-accent'
                      }`}
                    >
                      {row.isBaseline ? 'Baseline' : 'LLM'}
                    </span>
                  </td>
                  <td className="px-2 py-1.5 text-right">
                    {row.bugs_found > 0 ? (
                      <span className="text-danger font-semibold">{row.bugs_found}</span>
                    ) : (
                      <span className="text-text-dim">0</span>
                    )}
                  </td>
                  <td className="px-2 py-1.5 text-right text-text-dim">
                    {row.total_schedules}
                  </td>
                  <td className="px-2 py-1.5 text-right text-text-dim">
                    {row.total_executions || '—'}
                  </td>
                  <td className="px-2 py-1.5 text-right text-text-dim">
                    {row.rounds_used}
                  </td>
                  <td className="px-2 py-1.5 text-right text-text-dim">
                    {row.wall_time_s.toFixed(2)}s
                  </td>
                  <td className="px-2 py-1.5 text-right text-text-dim">
                    {row.time_to_first_bug_s != null ? `${row.time_to_first_bug_s.toFixed(1)}s` : '—'}
                  </td>
                  <td className="px-2 py-1.5 text-text-dim">
                    {row.triage_hint !== '-' ? (
                      <span className="px-1 py-0.5 rounded text-[9px] bg-purple-400/20 text-purple-400">
                        {row.triage_hint}
                      </span>
                    ) : '—'}
                  </td>
                  <td className="px-2 py-1.5 text-right">
                    {deltaStr === '—' ? (
                      <span className="text-text-dim">—</span>
                    ) : delta > 0 ? (
                      <span className="text-danger">{deltaStr}</span>
                    ) : (
                      <span className="text-success">{deltaStr}</span>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
