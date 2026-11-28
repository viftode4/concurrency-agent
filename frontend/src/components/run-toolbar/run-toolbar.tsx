import { useAppStore } from '@/stores/app-store'
import { useWebSocket } from '@/hooks/use-websocket'
import { useBatchRun } from '@/hooks/use-batch-run'
import { useElapsedTimer } from '@/hooks/use-elapsed-timer'
import type { ActionType, DetectMode, MemoryModel, OrderingMode } from '@/types/state'
import { Loader2, Play, Square, ChevronDown, Check as CheckIcon } from 'lucide-react'
import * as Select from '@radix-ui/react-select'
import * as Tooltip from '@radix-ui/react-tooltip'

const MEMORY_MODELS: Record<string, { value: MemoryModel; label: string; desc: string }[]> = {
  genmc: [
    { value: 'rc11', label: 'RC11', desc: 'C/C++11 Release-Consume (default)' },
    { value: 'sc', label: 'SC', desc: 'Sequential Consistency' },
    { value: 'tso', label: 'TSO', desc: 'Total Store Order (x86)' },
    { value: 'ra', label: 'RA', desc: 'Release-Acquire' },
    { value: 'imm', label: 'IMM', desc: 'Intermediate Memory Model' },
    { value: 'lkmm', label: 'LKMM', desc: 'Linux Kernel Memory Model' },
  ],
  nidhugg: [
    { value: 'tso', label: 'TSO', desc: 'Total Store Order (x86, default)' },
    { value: 'sc', label: 'SC', desc: 'Sequential Consistency' },
    { value: 'pso', label: 'PSO', desc: 'Partial Store Order (SPARC)' },
    { value: 'power', label: 'POWER', desc: 'IBM POWER architecture' },
    { value: 'arm', label: 'ARM', desc: 'ARM architecture' },
  ],
}

const inputCls =
  'bg-bg border border-border rounded-md text-text-primary px-2 py-1 text-xs font-sans'

const labelCls = 'text-[10px] uppercase tracking-wider text-text-dim font-semibold'

function RadixSelect<T extends string>({
  label,
  value,
  onValueChange,
  options,
}: {
  label: string
  value: T
  onValueChange: (val: T) => void
  options: { value: T; label: string; desc?: string }[]
}) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className={labelCls}>{label}</span>
      <Select.Root value={value} onValueChange={onValueChange}>
        <Select.Trigger
          aria-label={label}
          className="bg-bg border border-border rounded-md text-text-primary px-2 py-1 text-xs font-sans flex items-center gap-1.5 outline-none data-[placeholder]:text-text-dim min-w-[80px]"
        >
          <Select.Value />
          <Select.Icon>
            <ChevronDown className="w-3 h-3 text-text-dim" />
          </Select.Icon>
        </Select.Trigger>
        <Select.Portal>
          <Select.Content className="bg-bg border border-border rounded-md shadow-lg p-1 z-50 min-w-[160px]" position="popper" sideOffset={4}>
            <Select.Viewport>
              {options.map((opt) => (
                <Select.Item
                  key={opt.value}
                  value={opt.value}
                  className="text-xs px-2 py-1.5 rounded cursor-pointer outline-none text-text-primary data-[highlighted]:bg-accent/15 data-[highlighted]:text-accent flex items-center gap-1.5"
                >
                  <Select.ItemIndicator>
                    <CheckIcon className="w-3 h-3" />
                  </Select.ItemIndicator>
                  <Select.ItemText>
                    <span>{opt.label}</span>
                    {opt.desc && (
                      <span className="ml-1.5 text-text-dim text-[10px]">{opt.desc}</span>
                    )}
                  </Select.ItemText>
                </Select.Item>
              ))}
            </Select.Viewport>
          </Select.Content>
        </Select.Portal>
      </Select.Root>
    </div>
  )
}

export function RunToolbar() {
  const selectedFile = useAppStore((s) => s.selectedFile)
  const currentFileName = useAppStore((s) => s.currentFileName)
  const action = useAppStore((s) => s.action)
  const detectMode = useAppStore((s) => s.detectMode)
  const orderingMode = useAppStore((s) => s.orderingMode)
  const memoryModel = useAppStore((s) => s.memoryModel)
  const rounds = useAppStore((s) => s.rounds)
  const baselines = useAppStore((s) => s.baselines)
  const setAction = useAppStore((s) => s.setAction)
  const setDetectMode = useAppStore((s) => s.setDetectMode)
  const setOrderingMode = useAppStore((s) => s.setOrderingMode)
  const setMemoryModel = useAppStore((s) => s.setMemoryModel)
  const setRounds = useAppStore((s) => s.setRounds)
  const setBaselines = useAppStore((s) => s.setBaselines)
  const { connect, isRunning } = useWebSocket()
  const selectedFiles = useAppStore((s) => s.selectedFiles)
  const { startBatch, cancelBatch, isBatching, batchCurrentIndex, batchTotal } = useBatchRun()
  const elapsed = useElapsedTimer(isRunning)

  function handleRun() {
    if (isRunning) return

    if (selectedFiles.size > 1) {
      startBatch([...selectedFiles])
      return
    }

    if (!selectedFile) return

    switch (action) {
      case 'detect':
        connect('/ws/run', {
          path: selectedFile,
          mode: detectMode,
          rounds,
          baselines,
          ...(['genmc', 'nidhugg'].includes(detectMode) ? { memory_model: memoryModel } : {}),
        })
        break
      case 'ordering':
        connect('/ws/ordering', {
          path: selectedFile,
          mode: orderingMode,
          rounds,
        })
        break
      case 'repair':
        connect('/ws/repair', {
          path: selectedFile,
          rounds,
          memory_model: memoryModel,
        })
        break
    }
  }

  const actionLabel =
    action === 'detect'
      ? 'Detect'
      : action === 'ordering'
        ? 'Ordering'
        : 'Repair'

  return (
    <Tooltip.Provider delayDuration={300}>
      <div className="flex items-center bg-surface border-b border-border p-2.5 px-4 gap-3">
        {/* File name */}
        <Tooltip.Root>
          <Tooltip.Trigger asChild>
            <span className="font-mono text-xs text-text-dim max-w-[140px] truncate">
              {currentFileName || 'No file selected'}
            </span>
          </Tooltip.Trigger>
          <Tooltip.Portal>
            <Tooltip.Content
              className="bg-bg border border-border rounded px-2 py-1 text-xs text-text-primary shadow-lg z-50"
              sideOffset={4}
            >
              {selectedFile || 'Select a benchmark from the sidebar'}
              <Tooltip.Arrow className="fill-border" />
            </Tooltip.Content>
          </Tooltip.Portal>
        </Tooltip.Root>

        <div className="w-px h-5 bg-border" />

        {/* Action select */}
        <RadixSelect<ActionType>
          label="Action"
          value={action}
          onValueChange={setAction}
          options={[
            { value: 'detect', label: 'Detect', desc: 'Find concurrency bugs' },
            { value: 'ordering', label: 'Ordering', desc: 'Analyze memory orderings' },
            { value: 'repair', label: 'Repair', desc: 'Auto-fix weak memory bugs' },
          ]}
        />

        {/* Mode sub-select */}
        {action === 'detect' && (
          <RadixSelect<DetectMode>
            label="Tool"
            value={detectMode}
            onValueChange={setDetectMode}
            options={[
              { value: 'unified', label: 'Unified', desc: 'TSan + Controlled combined' },
              { value: 'tsan', label: 'TSan', desc: 'ThreadSanitizer with delay injection' },
              { value: 'controlled', label: 'Controlled', desc: 'Deterministic thread scheduler' },
              { value: 'genmc', label: 'GenMC', desc: 'Stateless model checker (weak memory)' },
              { value: 'nidhugg', label: 'Nidhugg', desc: 'DPOR model checker (weak memory)' },
              { value: 'probabilistic', label: 'Probabilistic', desc: 'LLM probability distributions, N samples per round' },
            ]}
          />
        )}

        {action === 'ordering' && (
          <RadixSelect<OrderingMode>
            label="Strategy"
            value={orderingMode}
            onValueChange={setOrderingMode}
            options={[
              { value: 'all', label: 'All', desc: 'Run all strategies' },
              { value: 'oneshot', label: 'One-shot', desc: 'Single LLM prediction' },
              { value: 'feedback', label: 'Feedback', desc: 'Iterative LLM + GenMC loop' },
              { value: 'random', label: 'Random', desc: 'Random baseline' },
            ]}
          />
        )}

        {/* Memory model selector */}
        {((action === 'detect' && ['genmc', 'nidhugg'].includes(detectMode)) || action === 'repair') && (
          <RadixSelect<MemoryModel>
            label="Memory Model"
            value={memoryModel}
            onValueChange={setMemoryModel}
            options={
              action === 'repair'
                ? MEMORY_MODELS['genmc']
                : MEMORY_MODELS[detectMode] ?? []
            }
          />
        )}

        <div className="w-px h-5 bg-border" />

        {/* Rounds input */}
        <div className="flex flex-col gap-0.5">
          <span className={labelCls}>Rounds</span>
          <input
            type="number"
            aria-label="Number of feedback rounds"
            className={`${inputCls} w-14 text-center`}
            min={1}
            max={10}
            value={rounds}
            onChange={(e) => setRounds(Number(e.target.value))}
          />
        </div>

        {/* Baselines checkbox */}
        {action === 'detect' && (
          <label className="flex items-center gap-1.5 text-xs text-text-dim cursor-pointer self-end pb-0.5">
            <input
              type="checkbox"
              checked={baselines}
              onChange={(e) => setBaselines(e.target.checked)}
            />
            Baselines
          </label>
        )}

        <div className="flex-1" />

        {/* Run button */}
        {isBatching ? (
          <button
            className="bg-danger text-white font-semibold rounded-md px-3.5 py-1.5 text-xs hover:brightness-110 transition-colors self-end"
            onClick={cancelBatch}
          >
            <span className="flex items-center gap-1.5">
              <Square className="w-3 h-3 shrink-0" />
              Running {batchCurrentIndex + 1}/{batchTotal}... Cancel
            </span>
          </button>
        ) : (
          <button
            className="bg-accent text-black font-semibold rounded-md px-3.5 py-1.5 text-xs disabled:opacity-50 disabled:cursor-not-allowed hover:brightness-110 transition-colors self-end"
            disabled={(!selectedFile && selectedFiles.size === 0) || isRunning}
            onClick={handleRun}
          >
            {isRunning ? (
              <span className="flex items-center gap-1.5">
                <Loader2 className="animate-spin h-3 w-3 shrink-0" />
                Running...
              </span>
            ) : selectedFiles.size > 1 ? (
              <span className="flex items-center gap-1.5">
                <Play className="w-3 h-3 shrink-0" />
                {`Run Batch (${selectedFiles.size} files)`}
              </span>
            ) : (
              <span className="flex items-center gap-1.5">
                <Play className="w-3 h-3 shrink-0" />
                {`Run ${actionLabel}`}
              </span>
            )}
          </button>
        )}

        <kbd className="text-[10px] text-text-dim bg-bg border border-border rounded px-1 py-0.5 font-mono self-end">
          &#x2318;&#x21B5;
        </kbd>

        {/* Elapsed timer */}
        <span className="font-mono text-xs text-text-dim self-end pb-0.5">
          {elapsed.toFixed(1)}s
        </span>
      </div>
    </Tooltip.Provider>
  )
}
