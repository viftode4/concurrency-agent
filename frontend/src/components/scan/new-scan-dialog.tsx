import { useState, useCallback, useRef, useMemo } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useSuitesQuery } from '@/hooks/queries'
import { useWebSocket } from '@/hooks/use-websocket'
import { useShiki } from '@/hooks/use-shiki'
import { useSourceCode } from '@/hooks/use-source-code'
import { navigate } from '@/hooks/use-hash-router'
import { uploadCode } from '@/lib/api'
import type { DetectMode, MemoryModel } from '@/types/state'

const STRATEGIES: { id: DetectMode; name: string; desc: string; tools: string }[] = [
  { id: 'unified', name: 'Auto', desc: 'LLM picks the best approach. Tries TSan + Controlled scheduling together.', tools: 'tsan + controlled' },
  { id: 'tsan', name: 'TSan', desc: 'LLM predicts where to inject thread delays. ThreadSanitizer detects races at runtime.', tools: 'delay injection → -fsanitize=thread' },
  { id: 'controlled', name: 'Controlled', desc: 'LLM predicts exact thread execution order. Deterministic scheduler enforces it.', tools: 'LD_PRELOAD scheduler' },
  { id: 'genmc', name: 'GenMC', desc: 'LLM predicts atomic orderings. GenMC exhaustively checks under weak memory models.', tools: 'docker: genmc --memory-model' },
  { id: 'nidhugg', name: 'Nidhugg', desc: 'LLM guides DPOR model checker. Systematically explores thread schedules.', tools: 'docker: nidhugg --sc/--tso' },
  { id: 'probabilistic', name: 'Probabilistic', desc: 'LLM outputs probability distributions. Sampler draws N concrete schedules and tests each.', tools: 'distribution sampling → N runs' },
]

const MEMORY_MODELS: { id: MemoryModel; label: string }[] = [
  { id: 'rc11', label: 'RC11' },
  { id: 'sc', label: 'SC' },
  { id: 'tso', label: 'TSO' },
  { id: 'imm', label: 'IMM' },
  { id: 'ra', label: 'RA' },
]

type InputMode = 'browse' | 'paste' | 'upload'

export function NewScanDialog() {
  const show = useAppStore((s) => s.showNewScanDialog)
  const close = useAppStore((s) => s.setShowNewScanDialog)
  const { data: suites } = useSuitesQuery()
  const { connect } = useWebSocket()
  const { selectFile: fetchAndSelectFile } = useSourceCode()

  const [selectedFile, setSelectedFile] = useState<{ path: string; name: string; project: string } | null>(null)
  const [strategy, setStrategy] = useState<DetectMode>('unified')
  const [memoryModel, setMemoryModel] = useState<MemoryModel>('rc11')
  const [rounds, setRounds] = useState(3)
  const [baselines, setBaselines] = useState(true)
  const [skipLlm, setSkipLlm] = useState(false)
  const [inputMode, setInputMode] = useState<InputMode>('browse')
  const [pastedCode, setPastedCode] = useState('')
  const [pastedFilename, setPastedFilename] = useState('my_code.c')
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const showMemoryModel = strategy === 'genmc' || strategy === 'nidhugg'
  const hasFile = selectedFile !== null
  const hasPastedCode = pastedCode.trim().length > 0

  const handleUploadFile = useCallback(async (file: File) => {
    const text = await file.text()
    setUploading(true)
    try {
      const result = await uploadCode(text, file.name)
      setSelectedFile({ path: result.path, name: result.name, project: 'Uploaded' })
      setInputMode('browse') // switch to showing the selected file
    } catch {
      // stay in upload mode
    } finally {
      setUploading(false)
    }
  }, [])

  const handlePasteSubmit = useCallback(async () => {
    if (!pastedCode.trim()) return
    setUploading(true)
    try {
      const result = await uploadCode(pastedCode, pastedFilename)
      setSelectedFile({ path: result.path, name: result.name, project: 'Pasted' })
      setInputMode('browse')
    } catch {
      // stay in paste mode
    } finally {
      setUploading(false)
    }
  }, [pastedCode, pastedFilename])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    const file = e.dataTransfer.files[0]
    if (file) handleUploadFile(file)
  }, [handleUploadFile])

  const handleRun = useCallback(() => {
    if (!selectedFile) return

    fetchAndSelectFile(selectedFile.path)
    useAppStore.getState().setDetectMode(strategy)
    useAppStore.getState().setMemoryModel(memoryModel)
    useAppStore.getState().setRounds(rounds)
    useAppStore.getState().setBaselines(baselines)

    const params: Record<string, unknown> = {
      path: selectedFile.path,
      mode: strategy,
      rounds,
      baselines: skipLlm ? true : baselines,
    }
    if (skipLlm) {
      params.skip_llm = true
    }
    if (showMemoryModel) {
      params.memory_model = memoryModel
    }

    const scanId = connect('/ws/run', params)
    close(false)
    // Navigate directly to the scan result page — it shows live progress
    navigate(`/scans/${scanId}`)
  }, [selectedFile, strategy, memoryModel, rounds, baselines, skipLlm, showMemoryModel, connect, close, fetchAndSelectFile])

  if (!show) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={() => close(false)}>
      <div
        className="bg-[#161b22] border border-[#21262d] rounded-xl w-[580px] max-h-[90vh] overflow-y-auto shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-3 border-b border-[#21262d]">
          <span className="text-base font-semibold text-[#e6edf3]">New Scan</span>
          <button onClick={() => close(false)} className="text-[#8b949e] hover:text-[#e6edf3] text-lg">&times;</button>
        </div>

        {/* Body */}
        <div className="px-5 py-4 space-y-5">
          {/* File Input — three modes */}
          <Field label="Source Code">
            {/* Mode tabs */}
            <div className="flex gap-0 mb-2 border border-[#21262d] rounded-md overflow-hidden w-fit">
              {(['browse', 'paste', 'upload'] as InputMode[]).map((mode) => (
                <button
                  key={mode}
                  onClick={() => setInputMode(mode)}
                  className={`px-3 py-1 text-[11px] font-medium capitalize transition-colors ${
                    inputMode === mode
                      ? 'bg-[#e6edf3] text-[#0f1115]'
                      : 'bg-[#0f1115] text-[#8b949e] hover:text-[#c9d1d9]'
                  }`}
                >
                  {mode === 'browse' ? 'Browse Benchmarks' : mode === 'paste' ? 'Paste Code' : 'Upload File'}
                </button>
              ))}
            </div>

            {/* Selected file indicator */}
            {selectedFile && inputMode === 'browse' && (
              <div className="flex items-center gap-2 px-3 py-2 bg-[#0f1115] border border-[#21262d] rounded-lg mb-2">
                <span className="text-xs font-mono text-[#e6edf3]">{selectedFile.name}</span>
                <span className="text-[10px] text-[#8b949e]">{selectedFile.project}</span>
                <button
                  onClick={() => setSelectedFile(null)}
                  className="ml-auto text-[11px] text-[#8b949e] hover:text-[#e6edf3]"
                >
                  Clear
                </button>
              </div>
            )}

            {/* Browse mode */}
            {inputMode === 'browse' && !selectedFile && suites && (
              <div className="max-h-[180px] overflow-y-auto bg-[#0f1115] border border-[#21262d] rounded-lg">
                {Object.entries(suites).map(([suiteName, files]) => (
                  <div key={suiteName}>
                    <div className="px-3 py-1.5 text-[10px] text-[#8b949e] font-semibold uppercase tracking-wider bg-[#161b22] border-b border-[#21262d] sticky top-0">
                      {suiteName}
                    </div>
                    {files.map((f) => (
                      <div
                        key={f.path}
                        className="px-3 py-1.5 text-xs font-mono text-[#c9d1d9] hover:bg-[#1c2128] cursor-pointer"
                        onClick={() => setSelectedFile({ path: f.path, name: f.name, project: suiteName })}
                      >
                        {f.name}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}

            {/* Paste mode — with syntax highlighting */}
            {inputMode === 'paste' && (
              <PasteCodeEditor
                code={pastedCode}
                setCode={setPastedCode}
                filename={pastedFilename}
                setFilename={setPastedFilename}
                onSubmit={handlePasteSubmit}
                uploading={uploading}
                hasCode={hasPastedCode}
              />
            )}

            {/* Upload mode */}
            {inputMode === 'upload' && (
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={handleDrop}
                className="border-2 border-dashed border-[#21262d] rounded-lg p-8 text-center hover:border-[#30363d] transition-colors"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".c,.cpp,.cc,.h,.hpp,.go"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0]
                    if (file) handleUploadFile(file)
                  }}
                />
                {uploading ? (
                  <div className="text-xs text-[#8b949e]">Uploading...</div>
                ) : selectedFile ? (
                  <div>
                    <div className="text-xs font-mono text-[#e6edf3] mb-1">{selectedFile.name}</div>
                    <div className="text-[11px] text-[#8b949e]">File ready for scanning</div>
                    <button
                      onClick={() => setSelectedFile(null)}
                      className="mt-2 text-[11px] text-[#8b949e] hover:text-[#e6edf3] underline"
                    >
                      Choose different file
                    </button>
                  </div>
                ) : (
                  <div>
                    <div className="text-sm text-[#8b949e] mb-1">
                      Drag & drop a .c or .cpp file here
                    </div>
                    <div className="text-[11px] text-[#484f58] mb-3">or</div>
                    <button
                      onClick={() => fileInputRef.current?.click()}
                      className="px-3 py-1.5 text-xs font-semibold bg-[#0f1115] border border-[#21262d] rounded-md text-[#c9d1d9] hover:border-[#30363d]"
                    >
                      Browse files
                    </button>
                  </div>
                )}
              </div>
            )}
          </Field>

          {/* Strategy */}
          <Field label="Strategy" desc="How should ConcurrencyAgent look for bugs?">
            <div className="grid grid-cols-2 gap-2">
              {STRATEGIES.map((s) => (
                <button
                  key={s.id}
                  onClick={() => setStrategy(s.id)}
                  className={`text-left p-3 rounded-lg border transition-colors ${
                    strategy === s.id
                      ? 'border-[#e6edf3] bg-[#1c2128]'
                      : 'border-[#21262d] bg-[#0f1115] hover:border-[#30363d]'
                  }`}
                >
                  <div className="text-[13px] font-semibold text-[#e6edf3]">
                    {s.name}
                    {s.id === 'unified' && <span className="text-[10px] font-normal text-[#8b949e] ml-1.5">recommended</span>}
                  </div>
                  <div className="text-[11px] text-[#8b949e] mt-0.5 leading-snug">{s.desc}</div>
                  <div className="text-[10px] font-mono text-[#484f58] mt-1.5">{s.tools}</div>
                </button>
              ))}
            </div>
          </Field>

          {/* Memory Model */}
          {showMemoryModel && (
            <Field label="Memory Model" desc="Which hardware memory model to check against">
              <div className="flex gap-1.5 flex-wrap">
                {MEMORY_MODELS.map((mm) => (
                  <button
                    key={mm.id}
                    onClick={() => setMemoryModel(mm.id)}
                    className={`px-2.5 py-1 rounded text-[11px] font-mono font-medium transition-colors ${
                      memoryModel === mm.id
                        ? 'bg-[#1c2128] border border-[#e6edf3] text-[#e6edf3]'
                        : 'bg-[#0f1115] border border-[#21262d] text-[#8b949e] hover:border-[#30363d]'
                    }`}
                  >
                    {mm.label}
                  </button>
                ))}
              </div>
            </Field>
          )}

          {/* Rounds */}
          <Field label="Feedback Rounds" desc="How many times should the LLM refine its prediction?">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setRounds((r) => Math.max(1, r - 1))}
                className="w-8 h-8 rounded-md border border-[#21262d] bg-[#0f1115] text-[#8b949e] hover:border-[#30363d] hover:text-[#e6edf3] text-sm flex items-center justify-center"
              >
                −
              </button>
              <input
                type="number"
                value={rounds}
                onChange={(e) => setRounds(Math.max(1, Math.min(10, parseInt(e.target.value) || 1)))}
                className="w-12 h-8 text-center rounded-md border border-[#21262d] bg-[#0f1115] text-[#e6edf3] text-base font-semibold [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
              />
              <button
                onClick={() => setRounds((r) => Math.min(10, r + 1))}
                className="w-8 h-8 rounded-md border border-[#21262d] bg-[#0f1115] text-[#8b949e] hover:border-[#30363d] hover:text-[#e6edf3] text-sm flex items-center justify-center"
              >
                +
              </button>
              <span className="text-[11px] text-[#8b949e] ml-1">More rounds = higher chance, but slower</span>
            </div>
          </Field>

          {/* LLM + Baselines toggles */}
          <div className="space-y-3">
            <div className="flex items-center gap-2.5">
              <button
                onClick={() => {
                  setSkipLlm(!skipLlm)
                  if (!skipLlm) setBaselines(true) // force baselines on when skipping LLM
                }}
                className={`w-9 h-5 rounded-full relative transition-colors ${skipLlm ? 'bg-[#f85149]' : 'bg-[#21262d]'}`}
              >
                <div className={`w-4 h-4 rounded-full absolute top-0.5 transition-all ${skipLlm ? 'left-[18px] bg-[#0f1115]' : 'left-0.5 bg-[#8b949e]'}`} />
              </button>
              <div>
                <div className="text-xs text-[#c9d1d9]">Skip LLM (baselines only)</div>
                <div className="text-[11px] text-[#8b949e]">
                  Run only the non-AI baselines for the selected strategy. No LLM API calls.
                </div>
              </div>
            </div>

            {!skipLlm && (
              <div className="flex items-center gap-2.5">
                <button
                  onClick={() => setBaselines(!baselines)}
                  className={`w-9 h-5 rounded-full relative transition-colors ${baselines ? 'bg-[#e6edf3]' : 'bg-[#21262d]'}`}
                >
                  <div className={`w-4 h-4 rounded-full absolute top-0.5 transition-all ${baselines ? 'left-[18px] bg-[#0f1115]' : 'left-0.5 bg-[#8b949e]'}`} />
                </button>
                <div>
                  <div className="text-xs text-[#c9d1d9]">Run baselines alongside LLM</div>
                  <div className="text-[11px] text-[#8b949e]">Also run random + stress testing to compare against LLM-guided results</div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex justify-end gap-2 px-5 py-3 border-t border-[#21262d]">
          <button
            onClick={() => close(false)}
            className="px-4 py-1.5 rounded-md text-[13px] border border-[#21262d] text-[#c9d1d9] hover:border-[#30363d]"
          >
            Cancel
          </button>
          <button
            onClick={handleRun}
            disabled={!hasFile}
            className="px-4 py-1.5 rounded-md text-[13px] font-semibold bg-[#e6edf3] text-[#0f1115] hover:bg-[#c9d1d9] disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Run Scan
          </button>
        </div>
      </div>
    </div>
  )
}

function PasteCodeEditor({
  code, setCode, filename, setFilename, onSubmit, uploading, hasCode,
}: {
  code: string; setCode: (v: string) => void
  filename: string; setFilename: (v: string) => void
  onSubmit: () => void; uploading: boolean; hasCode: boolean
}) {
  const { highlighter, isReady } = useShiki()
  const lang = filename.endsWith('.cpp') || filename.endsWith('.cc') ? 'cpp' : 'c'

  const highlightedHtml = useMemo(() => {
    if (!isReady || !highlighter || !code.trim()) return null
    try {
      return highlighter.codeToHtml(code, { lang, theme: 'github-dark' })
    } catch {
      return null
    }
  }, [highlighter, isReady, code, lang])

  return (
    <div className="space-y-2">
      <div className="flex gap-2">
        <input
          type="text"
          value={filename}
          onChange={(e) => setFilename(e.target.value)}
          placeholder="filename.c"
          className="flex-1 px-2.5 py-1.5 bg-[#0f1115] border border-[#21262d] rounded-md text-xs font-mono text-[#e6edf3] placeholder:text-[#484f58] focus:outline-none focus:border-[#30363d]"
        />
        <button
          onClick={onSubmit}
          disabled={!hasCode || uploading}
          className="px-3 py-1.5 text-xs font-semibold bg-[#e6edf3] text-[#0f1115] rounded-md hover:bg-[#c9d1d9] disabled:opacity-40"
        >
          {uploading ? 'Saving...' : 'Use This Code'}
        </button>
      </div>

      {/* Code editor area with highlighted overlay */}
      <div className="relative rounded-lg border border-[#21262d] overflow-hidden bg-[#0f1115]">
        {/* Highlighted preview layer (behind) */}
        {highlightedHtml && code.trim() && (
          <div
            className="absolute inset-0 pointer-events-none overflow-hidden p-3 [&_pre]:!bg-transparent [&_pre]:!m-0 [&_pre]:!p-0 [&_code]:!text-xs [&_code]:!leading-relaxed [&_code]:!font-mono"
            dangerouslySetInnerHTML={{ __html: highlightedHtml }}
          />
        )}
        {/* Textarea (transparent text when highlighted, visible caret) */}
        <textarea
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Paste your C/C++ code here..."
          rows={10}
          spellCheck={false}
          className={`relative w-full px-3 py-3 bg-transparent text-xs font-mono resize-y focus:outline-none leading-relaxed z-10 ${
            highlightedHtml && code.trim()
              ? 'text-transparent caret-[#c9d1d9]'
              : 'text-[#c9d1d9] placeholder:text-[#484f58]'
          }`}
          style={{ caretColor: '#c9d1d9' }}
        />
      </div>
      {code.trim() && (
        <div className="text-[10px] text-[#484f58]">
          {code.split('\n').length} lines · {lang.toUpperCase()} · {isReady ? 'syntax highlighted' : 'loading highlighter...'}
        </div>
      )}
    </div>
  )
}

function Field({ label, desc, children }: { label: string; desc?: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-xs font-semibold text-[#e6edf3] mb-1">{label}</div>
      {desc && <div className="text-[11px] text-[#8b949e] mb-2">{desc}</div>}
      {children}
    </div>
  )
}
