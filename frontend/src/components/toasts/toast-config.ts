import { toast } from 'sonner'
import type { WsMessage } from '@/types/ws'

export function fireWsToast(msg: WsMessage) {
  switch (msg.type) {
    case 'llm_request':
      toast.loading('Requesting LLM prediction...', { id: 'llm-wait' })
      break
    case 'prediction':
      toast.dismiss('llm-wait')
      toast(`${msg.bug_type} (${msg.confidence}% confidence)`, {
        description: `${msg.hints} hints, ${msg.steps} steps`,
        duration: 5000,
      })
      break
    case 'prob_prediction':
      toast.dismiss('llm-wait')
      toast(`Probabilistic: ${Math.round(msg.confidence * 100)}% confidence`, {
        description: `${msg.scheduler_distributions.length} sync points, ${msg.delay_distributions.length} delays, mode=${msg.detection_mode}`,
        duration: 5000,
      })
      break
    case 'bug_found':
      toast.error('Bug Found!', {
        description: msg.data,
        duration: 10000,
      })
      break
    case 'complete':
      toast.success('Pipeline complete', {
        description: msg.data,
        duration: 4000,
      })
      break
    case 'error':
      toast.error('Error', {
        description: msg.data,
        duration: 8000,
      })
      break
  }
}
