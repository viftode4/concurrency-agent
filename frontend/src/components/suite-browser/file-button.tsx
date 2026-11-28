import { FileCode, AlertCircle, CheckCircle2, Check } from 'lucide-react'
import * as Tooltip from '@radix-ui/react-tooltip'
import { cn } from '@/lib/utils'

interface FileButtonProps {
  name: string
  path: string
  isActive: boolean
  status?: 'bug' | 'clean' | null
  selected?: boolean
  onToggleSelect?: () => void
  onClick: () => void
}

export function FileButton({ name, path, isActive, status, selected, onToggleSelect, onClick }: FileButtonProps) {
  return (
    <Tooltip.Provider delayDuration={300}>
      <button
        onClick={onClick}
        className={cn(
          'w-full flex items-center justify-between px-3 py-1 text-left',
          'font-mono text-[11.5px] rounded transition-colors cursor-pointer',
          isActive
            ? 'bg-accent/12 text-accent'
            : 'text-text-dim hover:text-text-primary hover:bg-white/[0.03]',
          selected && 'ring-1 ring-accent/40',
        )}
      >
        {onToggleSelect && (
          <span
            role="checkbox"
            aria-checked={selected}
            tabIndex={0}
            onClick={(e) => { e.stopPropagation(); onToggleSelect() }}
            onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') { e.stopPropagation(); e.preventDefault(); onToggleSelect() } }}
            className={cn(
              'w-4 h-4 rounded border flex items-center justify-center shrink-0 mr-1.5 cursor-pointer',
              selected ? 'bg-accent border-accent' : 'border-border hover:border-text-dim',
            )}
          >
            {selected && <Check className="w-3 h-3 text-white" />}
          </span>
        )}
        <div className="flex items-center gap-1.5 min-w-0 flex-1">
          <FileCode className="w-3.5 h-3.5 shrink-0" />
          <Tooltip.Root>
            <Tooltip.Trigger asChild>
              <span className="truncate">{name}</span>
            </Tooltip.Trigger>
            <Tooltip.Portal>
              <Tooltip.Content
                className="bg-bg border border-border rounded px-2 py-1 text-xs text-text-primary shadow-lg z-50"
                sideOffset={4}
              >
                {path}
                <Tooltip.Arrow className="fill-border" />
              </Tooltip.Content>
            </Tooltip.Portal>
          </Tooltip.Root>
        </div>
        {status === 'bug' && (
          <AlertCircle className="ml-2 w-3.5 h-3.5 text-danger shrink-0" />
        )}
        {status === 'clean' && (
          <CheckCircle2 className="ml-2 w-3.5 h-3.5 text-success shrink-0" />
        )}
      </button>
    </Tooltip.Provider>
  )
}
