import type { RunResult } from './api'

interface WsMsgBase {
  data: string
}

export interface WsRound extends WsMsgBase {
  type: 'round'
  strategy: string
  round: number
  total: number
}

export interface WsPrediction extends WsMsgBase {
  type: 'prediction'
  hints: number
  steps: number
  bug_type: string
  confidence: number
}

export interface WsHint extends WsMsgBase {
  type: 'hint'
  action: string
  line: number
  thread: string
  reasoning: string
}

export interface WsStep extends WsMsgBase {
  type: 'step'
  thread_id: number
  operation: string
  reasoning: string
}

export interface WsBugFound extends WsMsgBase {
  type: 'bug_found'
  level: string
}

export interface WsNoBug extends WsMsgBase {
  type: 'no_bug'
}

export interface WsComplete extends WsMsgBase {
  type: 'complete'
}

export interface WsLlmRequest extends WsMsgBase {
  type: 'llm_request'
}

export interface WsHeader extends WsMsgBase {
  type: 'header'
}

export interface WsStatus extends WsMsgBase {
  type: 'status'
}

export interface WsError extends WsMsgBase {
  type: 'error'
}

export interface WsLog extends WsMsgBase {
  type: 'log'
  level?: string
}

export interface WsResult {
  type: 'result'
  data: RunResult
}

export interface WsOutput extends WsMsgBase {
  type: 'output'
}

export interface WsDone {
  type: 'done'
}

// ── Probabilistic pass message types ──

export interface WsProbPrediction extends WsMsgBase {
  type: 'prob_prediction'
  scheduler_distributions: Array<{
    sync_point: string
    line_number: number
    thread_weights: Array<{
      thread_id: string
      probability: number
      reasoning: string
    }>
  }>
  delay_distributions: Array<{
    thread_id: string
    line_number: number
    prob_inject: number
    mean_us: number
    std_us: number
    reasoning: string
  }>
  overall_reasoning: string
  confidence: number
  detection_mode: string
}

export interface WsProbSampleResult extends WsMsgBase {
  type: 'prob_sample_result'
  sample_index: number
  found_bug: boolean
  bug_type: string | null
  sanitizer_output: string
}

export interface WsProbRoundSummary extends WsMsgBase {
  type: 'prob_round_summary'
  round: number
  total_rounds: number
  total_samples: number
  bugs_this_round: number
  total_bugs_so_far: number
  total_schedules_so_far: number
}

export interface WsTriageResult extends WsMsgBase {
  type: 'triage_result'
  predicted_bug_type: string
  confidence: number
  recommended_passes: string[]
  reasoning: string
}

export type WsMessage =
  | WsRound
  | WsPrediction
  | WsHint
  | WsStep
  | WsBugFound
  | WsNoBug
  | WsComplete
  | WsLlmRequest
  | WsHeader
  | WsStatus
  | WsError
  | WsLog
  | WsResult
  | WsOutput
  | WsDone
  | WsProbPrediction
  | WsProbSampleResult
  | WsProbRoundSummary
  | WsTriageResult
