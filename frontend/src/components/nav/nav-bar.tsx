import { useHashRouter, navigate } from '@/hooks/use-hash-router'
import { useConfigQuery } from '@/hooks/queries'
import { useAppStore } from '@/stores/app-store'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', path: '/' },
  { id: 'projects', label: 'Projects', path: '/projects' },
  { id: 'scans', label: 'Scans', path: '/scans' },
] as const

function activeTab(page: string): string {
  if (page === 'dashboard') return 'dashboard'
  if (page === 'projects' || page === 'project-detail') return 'projects'
  if (page === 'scans' || page === 'scan-result' || page === 'run-detail') return 'scans'
  return 'dashboard'
}

export function NavBar() {
  const route = useHashRouter()
  const { data: config } = useConfigQuery()
  const wsConnected = useAppStore((s) => s.wsConnected)
  const isRunning = useAppStore((s) => s.activeRun !== null)
  const setShowNewScan = useAppStore((s) => s.setShowNewScanDialog)
  const current = activeTab(route.page)

  return (
    <nav className="flex items-center px-5 py-2 border-b border-[#21262d] bg-[#0e1117]">
      {/* Brand */}
      <span
        className="text-sm font-semibold text-[#e6edf3] cursor-pointer"
        onClick={() => navigate('/')}
      >
        ConcurrencyAgent
      </span>

      {/* Tabs */}
      <div className="flex gap-0 ml-6">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            onClick={() => navigate(item.path)}
            className={`px-3.5 py-1.5 text-[13px] cursor-pointer border-b-2 transition-colors ${
              current === item.id
                ? 'text-[#e6edf3] border-[#e6edf3]'
                : 'text-[#8b949e] border-transparent hover:text-[#c9d1d9]'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {/* Right side */}
      <div className="ml-auto flex items-center gap-3">
        {isRunning && (
          <div className="flex items-center gap-2 text-xs text-[#8b949e]">
            <div className="w-3 h-3 border-2 border-[#21262d] border-t-[#e6edf3] rounded-full animate-spin" />
            <span>Scanning...</span>
          </div>
        )}
        {config?.model && (
          <span className="text-[11px] font-mono text-[#484f58]">
            {config.model}
          </span>
        )}
        <div
          className={`w-1.5 h-1.5 rounded-full ${wsConnected ? 'bg-[#3fb950]' : 'bg-[#484f58]'}`}
        />
        <button
          onClick={() => setShowNewScan(true)}
          className="bg-[#e6edf3] text-[#0f1115] px-3.5 py-1 rounded-md text-xs font-semibold hover:bg-[#c9d1d9] transition-colors"
        >
          New Scan
        </button>
      </div>
    </nav>
  )
}
