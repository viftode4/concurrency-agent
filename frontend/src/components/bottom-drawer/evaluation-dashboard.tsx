import { Download, ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import { useResultsQuery } from '@/hooks/queries'
import { useSortableTable } from '@/hooks/use-sortable-table'
import { downloadBlob } from '@/lib/export'
import { cn } from '@/lib/utils'
import { Skeleton } from '@/components/ui/skeleton'

interface DetectionBenchmark {
  name: string
  llm_found: boolean
  llm_round: number
  random_found: boolean
  random_detail: string
}

interface DetectionSuite {
  total_benchmarks: number
  llm_total: number
  random_total: number
  llm_rate: string
  random_rate: string
  benchmarks?: DetectionBenchmark[]
}

interface OrderingMethod {
  accuracy: number
  safety_rate: number
  unsafe_rate: number
}

interface RepairBenchmarkEntry {
  has_bug: boolean
  repaired: boolean
  rounds: number
}

interface RepairSuite {
  benchmarks?: Record<string, RepairBenchmarkEntry>
}

interface EvaluationPhases {
  detection?: { suites: Record<string, DetectionSuite> }
  ordering?: { suites: Record<string, Record<string, OrderingMethod>> }
  repair?: { suites: Record<string, RepairSuite> }
}

interface EvaluationResults {
  phases: EvaluationPhases
  summary?: {
    detection?: { total: number; llm_rate: string; random_rate: string }
    repair?: { total_repaired: string }
  }
  [key: string]: unknown
}

const SUITE_NAMES: Record<string, string> = {
  sctbench_easy: 'SCTBench Easy',
  sctbench_hard: 'SCTBench Hard',
  dining_phil: 'Dining Phil.',
  inspect: 'Inspect',
  convul_cve: 'ConVul CVEs',
}

function computeOrderingStats(suites: Record<string, Record<string, OrderingMethod>>) {
  const allMethods: { method: string; unsafe_rate: number }[] = []
  let randomUnsafe = 0
  let hasRandom = false

  for (const methods of Object.values(suites)) {
    for (const [method, m] of Object.entries(methods)) {
      if (method === 'Random guess') {
        randomUnsafe = m.unsafe_rate
        hasRandom = true
      } else if (method !== 'Exhaustive GenMC') {
        allMethods.push({ method, unsafe_rate: m.unsafe_rate })
      }
    }
  }

  if (allMethods.length === 0) return { avgUnsafe: 0, label: 'N/A' }
  const avgUnsafe = allMethods.reduce((sum, m) => sum + m.unsafe_rate, 0) / allMethods.length
  const improvement = hasRandom && randomUnsafe > 0
    ? ((randomUnsafe - avgUnsafe) / randomUnsafe * 100).toFixed(0)
    : null
  return {
    avgUnsafe,
    label: `${(avgUnsafe * 100).toFixed(1)}% unsafe${improvement ? `, ${improvement}% better than random` : ''}`,
  }
}

function computeRepairStats(suites: Record<string, RepairSuite>) {
  let totalBuggy = 0
  let totalRepaired = 0
  let roundsSum = 0
  let roundsCount = 0

  for (const s of Object.values(suites)) {
    if (s.benchmarks) {
      for (const b of Object.values(s.benchmarks)) {
        if (b.has_bug) {
          totalBuggy++
          if (b.repaired) {
            totalRepaired++
            roundsSum += b.rounds
            roundsCount++
          }
        }
      }
    }
  }

  const successRate = totalBuggy > 0 ? ((totalRepaired / totalBuggy) * 100).toFixed(0) : '0'
  const avgRounds = roundsCount > 0 ? (roundsSum / roundsCount).toFixed(1) : '0'
  return { successRate, avgRounds, totalBuggy, totalRepaired }
}

function SortableHeader<K>({ label, sortKey, sort, onToggle }: {
  label: string
  sortKey: K
  sort: { key: K | null; dir: 'asc' | 'desc' | null }
  onToggle: (key: K) => void
}) {
  const active = sort.key === sortKey
  const Icon = active && sort.dir === 'asc' ? ChevronUp : active && sort.dir === 'desc' ? ChevronDown : ChevronsUpDown
  return (
    <th
      className={cn("px-3 py-2 text-left text-xs font-medium cursor-pointer select-none hover:text-text",
        active ? "text-accent" : "text-text-dim")}
      onClick={() => onToggle(sortKey)}
    >
      <span className="inline-flex items-center gap-1">
        {label}
        <Icon className="w-3 h-3" />
      </span>
    </th>
  )
}

function StatCard({
  label,
  value,
  detail,
  color,
}: {
  label: string
  value: string
  detail: string
  color: string
}) {
  return (
    <div className="bg-surface rounded-lg p-4 border border-border">
      <div className="text-xs text-text-dim mb-1">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
      <div className="text-[11px] text-text-dim mt-1">{detail}</div>
    </div>
  )
}

interface DetectionRow {
  key: string
  label: string
  total: number
  llmTotal: number
  randomTotal: number
  llmRate: string
  randomRate: string
}

function DetectionTable({ suites }: { suites: Record<string, DetectionSuite> }) {
  const rows: DetectionRow[] = Object.entries(suites).map(([key, s]) => ({
    key,
    label: SUITE_NAMES[key] ?? key,
    total: s.total_benchmarks,
    llmTotal: s.llm_total,
    randomTotal: s.random_total,
    llmRate: s.llm_rate,
    randomRate: s.random_rate,
  }))

  const { sorted, sort, toggleSort } = useSortableTable(rows)

  let totalBench = 0
  let totalLlm = 0
  let totalRandom = 0
  for (const r of rows) {
    totalBench += r.total
    totalLlm += r.llmTotal
    totalRandom += r.randomTotal
  }

  return (
    <div className="bg-surface rounded-lg border border-border p-4">
      <h3 className="text-sm font-semibold mb-3">
        Phase 1 &mdash; Bug Detection
      </h3>
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            <SortableHeader label="Suite" sortKey="label" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Total" sortKey="total" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="LLM" sortKey="llmTotal" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Random" sortKey="randomTotal" sort={sort} onToggle={toggleSort} />
          </tr>
        </thead>
        <tbody>
          {sorted.map(r => {
            const llmWins = r.llmTotal >= r.randomTotal
            return (
              <tr key={r.key} className="border-b border-border/50">
                <td className="px-3 py-1.5">{r.label}</td>
                <td className="px-3 py-1.5 text-right">{r.total}</td>
                <td className={`px-3 py-1.5 text-right font-semibold ${llmWins ? 'text-success' : 'text-danger'}`}>
                  {r.llmRate}
                </td>
                <td className={`px-3 py-1.5 text-right font-semibold ${!llmWins ? 'text-success' : 'text-danger'}`}>
                  {r.randomRate}
                </td>
              </tr>
            )
          })}
          <tr className="font-bold border-t-2 border-border">
            <td className="px-3 py-1.5">Total</td>
            <td className="px-3 py-1.5 text-right">{totalBench}</td>
            <td className="px-3 py-1.5 text-right">{totalLlm}/{totalBench}</td>
            <td className="px-3 py-1.5 text-right">{totalRandom}/{totalBench}</td>
          </tr>
        </tbody>
      </table>
    </div>
  )
}

interface DetailRow {
  name: string
  llm_found: boolean
  llm_round: number
  random_found: boolean
  random_detail: string
}

function DetectionDetail({ suites }: { suites: Record<string, DetectionSuite> }) {
  const allBenchmarks: DetailRow[] = []
  for (const s of Object.values(suites)) {
    if (s.benchmarks) {
      for (const b of s.benchmarks) {
        allBenchmarks.push(b)
      }
    }
  }

  const { sorted, sort, toggleSort } = useSortableTable(allBenchmarks)

  if (allBenchmarks.length === 0) return null

  return (
    <div className="bg-surface rounded-lg border border-border p-4">
      <h3 className="text-sm font-semibold mb-3">Per-Benchmark Detail</h3>
      <div className="max-h-[200px] overflow-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-border">
              <SortableHeader label="File" sortKey="name" sort={sort} onToggle={toggleSort} />
              <SortableHeader label="LLM" sortKey="llm_found" sort={sort} onToggle={toggleSort} />
              <SortableHeader label="Random" sortKey="random_found" sort={sort} onToggle={toggleSort} />
            </tr>
          </thead>
          <tbody>
            {sorted.map((b, i) => (
              <tr key={i} className="border-b border-border/50">
                <td className="px-3 py-1 font-mono text-[11px]">{b.name}</td>
                <td className="px-3 py-1 text-center">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                      b.llm_found
                        ? 'bg-success/20 text-success'
                        : 'bg-danger/20 text-danger'
                    }`}
                  >
                    {b.llm_found ? `R${b.llm_round}` : 'miss'}
                  </span>
                </td>
                <td className="px-3 py-1 text-center">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                      b.random_found
                        ? 'bg-success/20 text-success'
                        : 'bg-danger/20 text-danger'
                    }`}
                  >
                    {b.random_detail}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

interface OrderingRow {
  suite: string
  suiteLabel: string
  method: string
  accuracy: number
  safeRate: number
  unsafeRate: number
}

function OrderingTable({ suites }: { suites: Record<string, Record<string, OrderingMethod>> }) {
  const rows: OrderingRow[] = []
  for (const [suiteName, methods] of Object.entries(suites)) {
    const suiteLabel = suiteName === 'hand_crafted' ? 'Hand-crafted (10)' : 'External (5)'
    for (const [method, m] of Object.entries(methods)) {
      if (method === 'Exhaustive GenMC') continue
      rows.push({
        suite: suiteName,
        suiteLabel,
        method,
        accuracy: m.accuracy,
        safeRate: m.safety_rate,
        unsafeRate: m.unsafe_rate,
      })
    }
  }

  const { sorted, sort, toggleSort } = useSortableTable(rows)

  return (
    <div className="bg-surface rounded-lg border border-border p-4">
      <h3 className="text-sm font-semibold mb-3">
        Phase 2 &mdash; Ordering Analysis
      </h3>
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            <SortableHeader label="Set" sortKey="suiteLabel" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Method" sortKey="method" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Acc" sortKey="accuracy" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Safe" sortKey="safeRate" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Unsafe" sortKey="unsafeRate" sort={sort} onToggle={toggleSort} />
          </tr>
        </thead>
        <tbody>
          {sorted.map(r => (
            <tr key={`${r.suite}-${r.method}`} className="border-b border-border/50">
              <td className="px-3 py-1.5">{r.suiteLabel}</td>
              <td className="px-3 py-1.5 text-[11px]">{r.method}</td>
              <td className="px-3 py-1.5 text-right">{(r.accuracy * 100).toFixed(0)}%</td>
              <td className="px-3 py-1.5 text-right">{(r.safeRate * 100).toFixed(0)}%</td>
              <td className="px-3 py-1.5 text-right">
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                    r.unsafeRate === 0
                      ? 'bg-success/20 text-success'
                      : 'bg-danger/20 text-danger'
                  }`}
                >
                  {(r.unsafeRate * 100).toFixed(0)}%
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

interface RepairRow {
  name: string
  hasBug: boolean
  repaired: boolean
  rounds: number
}

function RepairTable({ suites }: { suites: Record<string, RepairSuite> }) {
  const allBenchmarks: RepairRow[] = []
  for (const suite of Object.values(suites)) {
    if (suite.benchmarks) {
      for (const [name, b] of Object.entries(suite.benchmarks)) {
        allBenchmarks.push({
          name,
          hasBug: b.has_bug,
          repaired: b.repaired,
          rounds: b.rounds,
        })
      }
    }
  }

  const { sorted, sort, toggleSort } = useSortableTable(allBenchmarks)

  return (
    <div className="bg-surface rounded-lg border border-border p-4">
      <h3 className="text-sm font-semibold mb-3">
        Phase 3 &mdash; Autonomous Repair
      </h3>
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-border">
            <SortableHeader label="File" sortKey="name" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Bug?" sortKey="hasBug" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Fixed?" sortKey="repaired" sort={sort} onToggle={toggleSort} />
            <SortableHeader label="Rounds" sortKey="rounds" sort={sort} onToggle={toggleSort} />
          </tr>
        </thead>
        <tbody>
          {sorted.map(({ name, hasBug, repaired, rounds }) => (
            <tr key={name} className="border-b border-border/50">
              <td className="px-3 py-1 font-mono text-[11px]">{name}</td>
              <td className="px-3 py-1 text-center">
                {hasBug ? (
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-danger/20 text-danger">
                    yes
                  </span>
                ) : (
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-success/20 text-success">
                    clean
                  </span>
                )}
              </td>
              <td className="px-3 py-1 text-center">
                {hasBug ? (
                  repaired ? (
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-success/20 text-success">
                      fixed
                    </span>
                  ) : (
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-danger/20 text-danger">
                      no
                    </span>
                  )
                ) : (
                  '\u2014'
                )}
              </td>
              <td className="px-3 py-1 text-right font-mono text-text-dim">
                {hasBug ? rounds : '\u2014'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function EvaluationDashboard() {
  const { data: results, isLoading } = useResultsQuery()
  const r = results as EvaluationResults | undefined

  if (isLoading) {
    return (
      <div className="p-4 space-y-4">
        <div className="grid grid-cols-3 gap-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="bg-surface rounded-lg p-4 border border-border space-y-2">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-7 w-16" />
              <Skeleton className="h-3 w-28" />
            </div>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-3">
          {Array.from({ length: 2 }).map((_, i) => (
            <div key={i} className="bg-surface rounded-lg border border-border p-4 space-y-3">
              <Skeleton className="h-4 w-32" />
              {Array.from({ length: 4 }).map((_, j) => (
                <Skeleton key={j} className="h-4 w-full" />
              ))}
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (!r || !r.phases) {
    return (
      <div className="flex items-center justify-center h-full text-text-dim text-sm">
        No pre-computed results found
      </div>
    )
  }

  const det = r.summary?.detection
  const detSuites = r.phases?.detection?.suites
  const ordSuites = r.phases?.ordering?.suites
  const repSuites = r.phases?.repair?.suites

  const orderingStats = ordSuites ? computeOrderingStats(ordSuites) : null
  const repairStats = repSuites ? computeRepairStats(repSuites) : null

  return (
    <div className="p-4 space-y-4">
      {/* Export button */}
      <div className="flex justify-end">
        <button
          onClick={() => {
            if (r) downloadBlob(JSON.stringify(r, null, 2), 'evaluation-results.json', 'application/json')
          }}
          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium rounded-md
            bg-surface-2 text-text-dim hover:text-text hover:bg-surface-3 transition-colors"
        >
          <Download className="w-3.5 h-3.5" />
          Export JSON
        </button>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-3 gap-3">
        <StatCard
          label={`Detection (${det?.total ?? '?'} benchmarks)`}
          value={det?.llm_rate ?? '?'}
          detail={`LLM vs ${det?.random_rate ?? '?'} Random`}
          color="text-accent"
        />
        <StatCard
          label="Ordering Safety"
          value={orderingStats ? `${(orderingStats.avgUnsafe * 100).toFixed(0)}%` : '?'}
          detail={orderingStats?.label ?? 'No ordering data'}
          color="text-success"
        />
        <StatCard
          label="Repair Success"
          value={repairStats ? `${repairStats.totalRepaired}/${repairStats.totalBuggy}` : '?'}
          detail={repairStats ? `${repairStats.successRate}% success, avg ${repairStats.avgRounds} rounds` : 'No repair data'}
          color="text-success"
        />
      </div>

      {/* Detection tables */}
      {detSuites && (
        <div className="grid grid-cols-2 gap-3">
          <DetectionTable suites={detSuites} />
          <DetectionDetail suites={detSuites} />
        </div>
      )}

      {/* Ordering + Repair */}
      <div className="grid grid-cols-2 gap-3">
        {ordSuites && <OrderingTable suites={ordSuites} />}
        {repSuites && <RepairTable suites={repSuites} />}
      </div>
    </div>
  )
}
