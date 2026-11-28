export interface BenchmarkFile {
  name: string
  path: string
}

export type SuitesMap = Record<string, BenchmarkFile[]>

export interface SourceResponse {
  source: string
  name: string
}

export interface ConfigResponse {
  backend: string
  model: string
}

export interface DemoResponse {
  demo: boolean
}

export interface PromptResponse {
  mode: string
  label: string
  prompt: string
  cleaned_source: string
  was_preprocessed: boolean
  char_count: number
  line_count: number
}

export interface PassResult {
  benchmark: string
  strategy: string
  total_schedules: number
  bugs_found: number
  wall_time_s: number
  first_bug_round?: number | null
  time_to_first_bug_s?: number | null
  llm_retry_attempts?: number
  total_executions?: number
  type_match_rate?: number
  strict_type_match_rate?: number
  bugs_in_prefix?: number
  bugs_in_fallback?: number
  rounds_used?: number | null
  rounds_available?: number | null
  adaptive_stopped?: boolean | null
  llm_normalization_fixes?: number
  triage_enabled?: boolean | null
  triage_bug_type?: string | null
}

export interface GroundTruthResponse {
  known_bug_types: string[]
  explanation?: string
}

export interface RunResult {
  source: string
  wall_time_s: number
  any_bug_found: boolean
  pass_results: PassResult[]
  baseline_results?: PassResult[]
}
