import type { WsMessage, WsRound, WsPrediction, WsHint, WsStep, WsBugFound } from '@/types/ws'
import type { LineHighlight } from '@/types/state'

export interface RoundGroup {
  strategy: string
  round: number
  total: number
  prediction: WsPrediction | null
  hints: WsHint[]
  steps: WsStep[]
  bugFound: WsBugFound | null
  noBug: boolean
  messages: WsMessage[]
}

export interface StrategyGroup {
  strategy: string
  rounds: RoundGroup[]
  totalBugsFound: number
  totalSchedules: number
}

export function groupByStrategy(messages: WsMessage[]): StrategyGroup[] {
  const roundGroups = extractRoundGroups(messages)
  const strategyMap = new Map<string, RoundGroup[]>()

  for (const rg of roundGroups) {
    const existing = strategyMap.get(rg.strategy) ?? []
    strategyMap.set(rg.strategy, [...existing, rg])
  }

  return Array.from(strategyMap.entries()).map(([strategy, rounds]) => ({
    strategy,
    rounds,
    totalBugsFound: rounds.filter((r) => r.bugFound !== null).length,
    totalSchedules: rounds.length,
  }))
}

export function extractRoundGroups(messages: WsMessage[]): RoundGroup[] {
  const groups: RoundGroup[] = []
  let current: RoundGroup | null = null

  for (const msg of messages) {
    if (msg.type === 'round') {
      if (current) groups.push(current)
      current = {
        strategy: (msg as WsRound).strategy,
        round: (msg as WsRound).round,
        total: (msg as WsRound).total,
        prediction: null,
        hints: [],
        steps: [],
        bugFound: null,
        noBug: false,
        messages: [msg],
      }
    } else if (current !== null) {
      current.messages = [...current.messages, msg]
      switch (msg.type) {
        case 'prediction':
          current.prediction = msg as WsPrediction
          break
        case 'hint':
          current.hints = [...current.hints, msg as WsHint]
          break
        case 'step':
          current.steps = [...current.steps, msg as WsStep]
          break
        case 'bug_found':
          current.bugFound = msg as WsBugFound
          break
        case 'no_bug':
          current.noBug = true
          break
      }
    }
  }

  if (current) groups.push(current)
  return groups
}

export function buildHighlightedLines(messages: WsMessage[]): Record<number, LineHighlight> {
  const result: Record<number, LineHighlight> = {}

  for (const msg of messages) {
    if (msg.type === 'hint') {
      const hint = msg as WsHint
      result[hint.line] = {
        cls: 'hl-hint',
        annotation: `${hint.action} (${hint.thread})`,
      }
    }
    if (msg.type === 'bug_found') {
      result[0] = { cls: 'hl-bug', annotation: (msg as WsBugFound).data }
    }
  }

  return result
}

export function extractPredictedBugTypes(messages: WsMessage[]): string[] {
  const types = new Set<string>()
  for (const msg of messages) {
    if (msg.type === 'prediction') {
      const pred = msg as WsPrediction
      if (pred.bug_type) types.add(pred.bug_type)
    }
  }
  return Array.from(types)
}

export function extractDetectedBugTypes(messages: WsMessage[]): string[] {
  const types = new Set<string>()
  for (const msg of messages) {
    if (msg.type === 'bug_found') {
      const bf = msg as WsBugFound
      if (bf.level) types.add(bf.level)
    }
  }
  return Array.from(types)
}

export function getWsMessageColor(type: string): string {
  const colors: Record<string, string> = {
    round: 'bg-accent/20 text-accent',
    prediction: 'bg-purple/20 text-purple',
    hint: 'bg-yellow-400/20 text-yellow-400',
    step: 'bg-blue-400/20 text-blue-400',
    bug_found: 'bg-danger/20 text-danger',
    no_bug: 'bg-success/20 text-success',
    result: 'bg-success/20 text-success',
    llm_request: 'bg-orange-400/20 text-orange-400',
    status: 'bg-border text-text-dim',
    error: 'bg-danger/20 text-danger',
    log: 'bg-border text-text-dim',
    done: 'bg-success/20 text-success',
    complete: 'bg-success/20 text-success',
    header: 'bg-border text-text-dim',
    output: 'bg-border text-text-dim',
  }
  return colors[type] ?? 'bg-border text-text-dim'
}
