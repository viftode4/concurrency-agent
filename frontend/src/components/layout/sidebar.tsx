import { SuiteBrowser } from '@/components/suite-browser/suite-browser'
import { SessionHistory } from '@/components/suite-browser/session-history'

export function Sidebar({ width }: { width: number }) {
  return (
    <aside style={{ width }} className="border-r border-border bg-surface flex flex-col overflow-hidden flex-shrink-0">
      <div className="px-3 pt-3 pb-1.5">
        <span className="text-[10px] font-semibold uppercase tracking-wider text-text-dim">
          Test Suites
        </span>
      </div>
      <SuiteBrowser />
      <div className="border-t border-border">
        <div className="px-3 pt-2 pb-1">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-text-dim">
            Recent Runs
          </span>
        </div>
        <div className="max-h-48 overflow-y-auto">
          <SessionHistory />
        </div>
      </div>
    </aside>
  )
}
