import type { WsMessage } from '@/types/ws'

export interface FilterGroup {
  label: string
  types: WsMessage['type'][]
  color: string
}

export const FILTER_GROUPS: FilterGroup[] = [
  { label: 'Results', types: ['prediction', 'prob_prediction', 'prob_round_summary', 'bug_found', 'no_bug', 'result'], color: 'warning' },
  { label: 'Steps', types: ['hint', 'step', 'round', 'prob_sample_result'], color: 'accent' },
  { label: 'System', types: ['status', 'llm_request', 'error', 'log'], color: 'text-dim' },
]

export function getSearchableText(msg: WsMessage): string {
  switch (msg.type) {
    case 'hint':
      return `${msg.action} ${msg.thread} ${msg.reasoning} L${msg.line}`
    case 'step':
      return `${msg.operation} ${msg.reasoning} T${msg.thread_id}`
    case 'prediction':
      return `${msg.bug_type} ${msg.data}`
    case 'prob_prediction':
      return `probabilistic ${msg.detection_mode} ${msg.overall_reasoning} confidence=${Math.round(msg.confidence * 100)}%`
    case 'prob_sample_result':
      return `sample ${msg.sample_index} ${msg.found_bug ? 'bug' : 'clean'} ${msg.bug_type ?? ''}`
    case 'prob_round_summary':
      return `round ${msg.round}/${msg.total_rounds} ${msg.bugs_this_round} bugs`
    case 'round':
      return `${msg.strategy} Round ${msg.round}/${msg.total}`
    case 'result':
      return msg.data.pass_results.map((r) => r.strategy).join(' ')
    case 'done':
      return 'done'
    default:
      return (msg as { data: string }).data ?? msg.type
  }
}
