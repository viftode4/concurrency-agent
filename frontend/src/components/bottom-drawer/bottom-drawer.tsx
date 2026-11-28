import { useAppStore } from '@/stores/app-store'
import { PromptViewer } from '@/components/bottom-drawer/prompt-viewer'
import { SessionRuns } from '@/components/bottom-drawer/session-runs'
import { EvaluationDashboard } from '@/components/bottom-drawer/evaluation-dashboard'

type Tab = 'prompt' | 'sessions' | 'evaluation'

const TABS: { key: Tab; label: (count: number) => string }[] = [
  { key: 'prompt', label: () => 'LLM Prompt' },
  { key: 'sessions', label: (n) => `Session Runs (${n})` },
  { key: 'evaluation', label: () => 'Evaluation' },
]

export function BottomDrawer({ height }: { height: number }) {
  const bottomDrawerOpen = useAppStore((s) => s.bottomDrawerOpen)
  const bottomDrawerTab = useAppStore((s) => s.bottomDrawerTab)
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const toggleDrawer = useAppStore((s) => s.toggleDrawer)
  const setDrawerTab = useAppStore((s) => s.setDrawerTab)

  function handleTabClick(tab: Tab) {
    if (bottomDrawerOpen && bottomDrawerTab === tab) {
      toggleDrawer()
    } else {
      setDrawerTab(tab)
    }
  }

  return (
    <div className="flex flex-col">
      {/* Toggle bar */}
      <div className="h-9 flex items-center bg-surface border-t border-border px-2 gap-1">
        {TABS.map(({ key, label }) => (
          <button
            key={key}
            className={`px-3 py-1 text-xs font-medium rounded-sm transition-colors ${
              bottomDrawerOpen && bottomDrawerTab === key
                ? 'text-accent border-b-2 border-accent'
                : 'text-text-dim hover:text-text-primary'
            }`}
            onClick={() => handleTabClick(key)}
          >
            {label(sessionHistory.length)}
          </button>
        ))}
      </div>

      {/* Panel content */}
      {bottomDrawerOpen && (
        <div style={{ height }} className="overflow-y-auto bg-bg border-t border-border">
          {bottomDrawerTab === 'prompt' && <PromptViewer />}
          {bottomDrawerTab === 'sessions' && <SessionRuns />}
          {bottomDrawerTab === 'evaluation' && <EvaluationDashboard />}
        </div>
      )}
    </div>
  )
}
