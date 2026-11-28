import { CheckCircle2, XCircle, Clock, Layers } from 'lucide-react'
import type { RunResult, PassResult } from '@/types/api'
import { getStrategyInfo } from '@/lib/strategy-labels'

interface ResultCardProps {
  result: RunResult
}

function PassResultRow({ pr }: { pr: PassResult }) {
  const info = getStrategyInfo(pr.strategy)
  return (
    <div className="py-1.5 border-b border-border/50 last:border-b-0">
      <div className="flex items-center justify-between text-[11px] font-mono">
        <div className="flex flex-col">
          <span className="text-text-primary font-semibold">{info.label}</span>
          {info.desc && <span className="text-[9px] text-text-dim font-sans">{info.desc}</span>}
        </div>
        <div className="flex gap-3 text-text-dim items-center">
          <span>
            {pr.bugs_found > 0 ? (
              <span className="inline-flex items-center gap-1 text-danger font-semibold">
                <XCircle className="w-3 h-3" />
                {pr.bugs_found} bug{pr.bugs_found > 1 ? 's' : ''}
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-success">
                <CheckCircle2 className="w-3 h-3" />
                clean
              </span>
            )}
          </span>
          <span className="inline-flex items-center gap-0.5">
            <Layers className="w-3 h-3" />
            {pr.total_executions ?? pr.total_schedules} runs
          </span>
          <span className="inline-flex items-center gap-0.5">
            <Clock className="w-3 h-3" />
            {pr.time_to_first_bug_s != null ? `${pr.time_to_first_bug_s.toFixed(1)}s` : `${pr.wall_time_s.toFixed(1)}s`}
          </span>
          {pr.first_bug_round != null && (
            <span className="text-[9px]">R{pr.first_bug_round}</span>
          )}
        </div>
      </div>
    </div>
  )
}

export function ResultCard({ result }: ResultCardProps) {
  return (
    <div className={`${result.any_bug_found ? 'bg-danger/5 border-danger/30' : 'bg-success/5 border-success/30'} border rounded-lg p-3 mb-2`}>
      <div className="flex items-center gap-2 mb-2">
        {result.any_bug_found ? (
          <XCircle className="w-4 h-4 text-danger shrink-0" />
        ) : (
          <CheckCircle2 className="w-4 h-4 text-success shrink-0" />
        )}
        <span className={`text-sm font-bold ${result.any_bug_found ? 'text-danger' : 'text-success'}`}>
          {result.any_bug_found ? 'Bug Detected' : 'No Bugs Found'}
        </span>
        <span className="ml-auto text-[10px] text-text-dim font-mono">
          {result.wall_time_s.toFixed(1)}s total
        </span>
      </div>

      <div className="text-[10px] uppercase tracking-wider text-text-dim font-semibold mb-1">
        LLM-Guided Strategies
      </div>
      <div className="space-y-0">
        {result.pass_results.map((pr, i) => (
          <PassResultRow key={i} pr={pr} />
        ))}
      </div>

      {result.baseline_results && result.baseline_results.length > 0 && (
        <>
          <div className="text-[10px] uppercase tracking-wider text-text-dim font-semibold mt-3 mb-1">
            Baselines (no LLM)
          </div>
          <div className="space-y-0">
            {result.baseline_results.map((pr, i) => (
              <PassResultRow key={i} pr={pr} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
