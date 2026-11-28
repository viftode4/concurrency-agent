import type { RunResult } from './api'
import type { WsMessage } from './ws'

export type ActionType = 'detect' | 'ordering' | 'repair'
export type DetectMode = 'unified' | 'tsan' | 'controlled' | 'genmc' | 'nidhugg' | 'probabilistic'
export type OrderingMode = 'all' | 'oneshot' | 'feedback' | 'random'
export type MemoryModel = 'sc' | 'tso' | 'rc11' | 'imm' | 'ra' | 'lkmm' | 'pso' | 'power' | 'arm'
export type PipelineStep = 'idle' | 'init' | 'llm' | 'execution' | 'result'

export interface LineHighlight {
  cls: 'hl-hint' | 'hl-bug' | 'hl-fix' | 'hl-prob'
  annotation?: string
}

export interface SessionEntry {
  id: string
  path: string
  fileName: string
  action: ActionType
  mode?: string
  bugFound: boolean | null
  timestamp: number
  elapsed: number
  result?: RunResult
  filePath?: string
  messages?: WsMessage[]
  memoryModel?: MemoryModel
  rounds?: number
  source?: string
}
