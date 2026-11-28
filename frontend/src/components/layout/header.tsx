import { Cpu, Wifi, WifiOff } from 'lucide-react'
import * as Tooltip from '@radix-ui/react-tooltip'
import { useConfigQuery, useDemoQuery } from '@/hooks/queries'
import { useAppStore } from '@/stores/app-store'
import { formatModelName } from '@/lib/strategy-labels'

export function Header() {
  const { data: config } = useConfigQuery()
  const { data: demoData } = useDemoQuery()
  const isDemo = demoData?.demo ?? false
  const wsConnected = useAppStore((s) => s.wsConnected)

  return (
    <header className="flex items-center justify-between px-5 py-3 border-b border-border bg-surface">
      <div>
        <h1 className="text-lg font-semibold text-accent tracking-tight flex items-center gap-2">
          <Cpu className="w-4 h-4 text-accent shrink-0" />
          ConcurrencyAgent
        </h1>
        <p className="text-xs text-text-dim">
          LLM-Guided Concurrency Bug Detection &amp; Repair
        </p>
      </div>

      <div className="flex items-center gap-2">
        <Tooltip.Provider delayDuration={300}>
          <Tooltip.Root>
            <Tooltip.Trigger asChild>
              <div className="flex items-center">
                {wsConnected ? (
                  <Wifi className="w-3.5 h-3.5 text-success" />
                ) : (
                  <WifiOff className="w-3.5 h-3.5 text-text-dim" />
                )}
              </div>
            </Tooltip.Trigger>
            <Tooltip.Portal>
              <Tooltip.Content
                className="bg-bg border border-border rounded px-2 py-1 text-xs text-text-primary shadow-lg z-50"
                sideOffset={5}
              >
                {wsConnected ? 'WebSocket connected' : 'Disconnected'}
                <Tooltip.Arrow className="fill-border" />
              </Tooltip.Content>
            </Tooltip.Portal>
          </Tooltip.Root>
        </Tooltip.Provider>
        {config && (
          <span className="rounded-full bg-surface px-2.5 py-0.5 text-[11px] font-mono text-text-dim border border-border">
            {formatModelName(config.model)}
          </span>
        )}
        {isDemo && (
          <span className="rounded-full bg-warning/15 px-2.5 py-0.5 text-[11px] font-semibold text-warning border border-warning/30">
            DEMO MODE
          </span>
        )}
      </div>
    </header>
  )
}
