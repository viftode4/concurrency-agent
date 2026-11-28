export interface StrategyInfo {
  label: string
  desc: string
}

export const STRATEGY_LABELS: Record<string, StrategyInfo> = {
  llm_guided: { label: 'LLM + TSan', desc: 'LLM-predicted delays verified by ThreadSanitizer' },
  llm_controlled: {
    label: 'LLM + Controlled',
    desc: 'LLM-predicted schedule executed by deterministic scheduler',
  },
  llm_unified: {
    label: 'LLM + Unified',
    desc: 'Combined TSan delay injection + controlled scheduling',
  },
  llm_genmc: {
    label: 'LLM + GenMC',
    desc: 'LLM-predicted weak memory orderings verified by GenMC',
  },
  llm_nidhugg: {
    label: 'LLM + Nidhugg',
    desc: 'LLM-predicted orderings verified by Nidhugg DPOR',
  },
  random: { label: 'Random Baseline', desc: 'Random delay injection (no LLM)' },
  pct: { label: 'PCT Baseline', desc: 'Probabilistic Concurrency Testing' },
  stress: { label: 'Stress Baseline', desc: 'Repeated execution under load' },
  random_controlled: {
    label: 'Random Controlled',
    desc: 'Random thread schedules (no LLM)',
  },
  random_unified: {
    label: 'Random Unified',
    desc: 'Random delays + random schedules',
  },
  genmc_blind: { label: 'GenMC Blind', desc: 'GenMC without LLM guidance' },
  // Aliases: backend tool_label emits bare names in round messages
  genmc: { label: 'LLM + GenMC', desc: 'LLM-predicted weak memory orderings verified by GenMC' },
  nidhugg: { label: 'LLM + Nidhugg', desc: 'LLM-predicted orderings verified by Nidhugg DPOR' },
  unified: { label: 'LLM + Unified', desc: 'Combined TSan delay injection + controlled scheduling' },
  probabilistic: {
    label: 'LLM + Probabilistic',
    desc: 'LLM-predicted probability distributions sampled into concrete schedules',
  },
}

export function getStrategyInfo(strategy: string): StrategyInfo {
  if (STRATEGY_LABELS[strategy]) return STRATEGY_LABELS[strategy]
  if (strategy.startsWith('random(seed=')) return { label: strategy, desc: 'Random baseline with fixed seed' }
  return { label: strategy, desc: '' }
}

export function formatModelName(raw: string): string {
  return raw
    .replace(/^claude-/, 'Claude ')
    .replace(/-(\d+)-(\d+)$/, ' $1.$2')
    .replace(/-/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace(/^Claude /, 'Claude ')
}
