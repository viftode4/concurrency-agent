import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { RunResult } from '@/types/api'
import type { WsMessage } from '@/types/ws'
import type {
  ActionType,
  DetectMode,
  MemoryModel,
  OrderingMode,
  PipelineStep,
  LineHighlight,
  SessionEntry,
} from '@/types/state'

interface ActiveRun {
  step: PipelineStep
  messages: WsMessage[]
  startTime: number
  lastResult: RunResult | null
  currentRound: number
  totalRounds: number
}

interface AppState {
  selectedFile: string | null
  currentSource: string
  currentFileName: string

  action: ActionType
  detectMode: DetectMode
  orderingMode: OrderingMode
  memoryModel: MemoryModel
  rounds: number
  baselines: boolean

  activeRun: ActiveRun | null
  lastRunMessages: WsMessage[]

  highlightedLines: Record<number, LineHighlight>
  sessionHistory: SessionEntry[]
  bottomDrawerOpen: boolean
  bottomDrawerTab: 'prompt' | 'sessions' | 'evaluation'
  wsConnected: boolean
  completedRunId: string | null
  resultsPanelTab: 'evidence' | 'rounds' | 'feed'
  showNewScanDialog: boolean

  selectedFiles: Set<string>
  batchQueue: string[]
  batchCurrentIndex: number
  batchResults: Map<string, SessionEntry>
}

interface AppActions {
  selectFile: (path: string, source: string, name: string) => void
  setAction: (action: ActionType) => void
  setDetectMode: (mode: DetectMode) => void
  setOrderingMode: (mode: OrderingMode) => void
  setMemoryModel: (model: MemoryModel) => void
  setRounds: (rounds: number) => void
  setBaselines: (baselines: boolean) => void
  startRun: () => void
  addWsMessage: (msg: WsMessage) => void
  endRun: () => void
  highlightLine: (line: number, highlight: LineHighlight) => void
  clearHighlights: () => void
  addSession: (entry: SessionEntry) => void
  updateSession: (id: string, updates: Partial<SessionEntry>) => void
  updateSessionDirect: (id: string, updates: Partial<SessionEntry>) => void
  toggleDrawer: () => void
  setDrawerTab: (tab: 'prompt' | 'sessions' | 'evaluation') => void
  setWsConnected: (connected: boolean) => void
  setCompletedRunId: (id: string | null) => void
  setResultsPanelTab: (tab: 'evidence' | 'rounds' | 'feed') => void
  setShowNewScanDialog: (show: boolean) => void

  toggleFileSelection: (path: string) => void
  selectAllInSuite: (paths: string[]) => void
  clearSelection: () => void
  startBatch: (files: string[]) => void
  advanceBatch: () => void
  endBatch: () => void
  addBatchResult: (path: string, entry: SessionEntry) => void
}

function deriveStep(msg: WsMessage, currentStep: PipelineStep): PipelineStep {
  switch (msg.type) {
    case 'status':
    case 'round':
      return 'init'
    case 'llm_request':
      return 'llm'
    case 'prediction':
    case 'hint':
    case 'step':
    case 'prob_prediction':
    case 'prob_sample_result':
      return 'execution'
    case 'bug_found':
    case 'no_bug':
    case 'complete':
    case 'result':
    case 'prob_round_summary':
      return 'result'
    default:
      return currentStep
  }
}

const MAX_SESSIONS = 50

export const useAppStore = create<AppState & AppActions>()(
  persist(
    (set, get) => ({
      selectedFile: null,
      currentSource: '',
      currentFileName: '',

      action: 'detect',
      detectMode: 'unified',
      orderingMode: 'all',
      memoryModel: 'rc11' as MemoryModel,
      rounds: 3,
      baselines: false,

      activeRun: null,
      lastRunMessages: [],
      highlightedLines: {},
      sessionHistory: [],
      bottomDrawerOpen: false,
      bottomDrawerTab: 'prompt',
      wsConnected: false,
      completedRunId: null,
      resultsPanelTab: 'evidence',
      showNewScanDialog: false,

      selectedFiles: new Set<string>(),
      batchQueue: [],
      batchCurrentIndex: -1,
      batchResults: new Map<string, SessionEntry>(),

      selectFile: (path, source, name) =>
        set({ selectedFile: path, currentSource: source, currentFileName: name, highlightedLines: {} }),

      setAction: (action) => set({ action }),
      setDetectMode: (mode) => set({ detectMode: mode }),
      setOrderingMode: (mode) => set({ orderingMode: mode }),
      setMemoryModel: (model) => set({ memoryModel: model }),
      setRounds: (rounds) => set({ rounds }),
      setBaselines: (baselines) => set({ baselines }),

      startRun: () =>
        set({
          activeRun: {
            step: 'init',
            messages: [],
            startTime: Date.now(),
            lastResult: null,
            currentRound: 0,
            totalRounds: 0,
          },
          highlightedLines: {},
          lastRunMessages: [],
        }),

      addWsMessage: (msg) => {
        const { activeRun } = get()
        if (!activeRun) return
        const newStep = deriveStep(msg, activeRun.step)
        const lastResult = msg.type === 'result' ? msg.data : activeRun.lastResult
        const currentRound =
          msg.type === 'round' ? msg.round : activeRun.currentRound
        const totalRounds =
          msg.type === 'round' ? msg.total : activeRun.totalRounds
        set({
          activeRun: {
            ...activeRun,
            step: newStep,
            messages: [...activeRun.messages, msg],
            lastResult,
            currentRound,
            totalRounds,
          },
        })
      },

      endRun: () => {
        const messages = get().activeRun?.messages ?? []
        set({ activeRun: null, lastRunMessages: messages })
      },

      highlightLine: (line, highlight) =>
        set((s) => ({ highlightedLines: { ...s.highlightedLines, [line]: highlight } })),

      clearHighlights: () => set({ highlightedLines: {} }),

      addSession: (entry) => {
        const { activeRun, currentSource, memoryModel, rounds } = get()
        const messages = activeRun?.messages ?? []
        const hasBug = messages.some((m) => m.type === 'bug_found')
        const hasNoBug = messages.some((m) => m.type === 'no_bug')
        const enriched = {
          ...entry,
          bugFound: hasBug ? true : hasNoBug ? false : entry.bugFound,
          result: activeRun?.lastResult ?? entry.result,
          messages: [...messages],
          memoryModel,
          rounds,
          source: currentSource,
        }
        set((s) => ({ sessionHistory: [enriched, ...s.sessionHistory].slice(0, MAX_SESSIONS) }))
      },

      updateSession: (id, updates) => {
        const { activeRun, currentSource } = get()
        const messages = activeRun?.messages ?? []
        const hasBug = messages.some((m) => m.type === 'bug_found')
        const hasNoBug = messages.some((m) => m.type === 'no_bug')
        set((s) => ({
          sessionHistory: s.sessionHistory.map((entry) =>
            entry.id === id
              ? {
                  ...entry,
                  ...updates,
                  bugFound: hasBug ? true : hasNoBug ? false : entry.bugFound,
                  result: activeRun?.lastResult ?? entry.result,
                  messages: [...messages],
                  source: currentSource || entry.source,
                }
              : entry,
          ),
        }))
      },

      updateSessionDirect: (id, updates) => {
        set((s) => ({
          sessionHistory: s.sessionHistory.map((entry) =>
            entry.id === id ? { ...entry, ...updates } : entry,
          ),
        }))
      },

      toggleDrawer: () => set((s) => ({ bottomDrawerOpen: !s.bottomDrawerOpen })),
      setDrawerTab: (tab) => set({ bottomDrawerTab: tab, bottomDrawerOpen: true }),
      setWsConnected: (connected) => set({ wsConnected: connected }),
      setCompletedRunId: (id) => set({ completedRunId: id }),
      setResultsPanelTab: (tab) => set({ resultsPanelTab: tab }),
      setShowNewScanDialog: (show) => set({ showNewScanDialog: show }),

      toggleFileSelection: (path) =>
        set((s) => {
          const next = new Set(s.selectedFiles)
          if (next.has(path)) next.delete(path)
          else next.add(path)
          return { selectedFiles: next }
        }),

      selectAllInSuite: (paths) =>
        set((s) => {
          const allSelected = paths.every((p) => s.selectedFiles.has(p))
          if (allSelected) {
            const next = new Set(s.selectedFiles)
            paths.forEach((p) => next.delete(p))
            return { selectedFiles: next }
          }
          const next = new Set(s.selectedFiles)
          paths.forEach((p) => next.add(p))
          return { selectedFiles: next }
        }),

      clearSelection: () => set({ selectedFiles: new Set<string>() }),

      startBatch: (files) =>
        set({ batchQueue: files, batchCurrentIndex: 0, batchResults: new Map<string, SessionEntry>() }),

      advanceBatch: () => {
        const { batchCurrentIndex, batchQueue } = get()
        const next = batchCurrentIndex + 1
        if (next >= batchQueue.length) {
          set({ batchCurrentIndex: -1, batchQueue: [] })
        } else {
          set({ batchCurrentIndex: next })
        }
      },

      endBatch: () => set({ batchCurrentIndex: -1, batchQueue: [] }),

      addBatchResult: (path, entry) =>
        set((s) => {
          const next = new Map(s.batchResults)
          next.set(path, entry)
          return { batchResults: next }
        }),
    }),
    {
      name: 'concurrency-agent-store',
      version: 1,
      partialize: (state) => ({
        sessionHistory: state.sessionHistory,
      }),
    },
  ),
)
