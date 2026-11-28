import type { SessionEntry } from '@/types/state'
import type { WsMessage } from '@/types/ws'
import { getStrategyInfo } from '@/lib/strategy-labels'
import { extractRoundGroups, extractDetectedBugTypes } from '@/lib/run-detail-helpers'

function resolveStrategy(entry: SessionEntry, messages: WsMessage[]): string {
  const roundGroups = extractRoundGroups(messages)
  const strategies = [...new Set(roundGroups.map((r) => r.strategy))]
  if (strategies.length > 0) {
    return strategies.map((s) => getStrategyInfo(s).label).join(', ')
  }
  // Fallback to entry mode
  if (entry.mode) {
    const info = getStrategyInfo(entry.mode)
    if (info.label !== entry.mode) return info.label
    // Try prefixing with llm_
    const llmInfo = getStrategyInfo(`llm_${entry.mode}`)
    if (llmInfo.label !== `llm_${entry.mode}`) return llmInfo.label
  }
  return entry.action === 'detect' ? 'detection' : entry.action
}

export function buildPlainEnglishSummary(entry: SessionEntry, messages: WsMessage[]): string {
  const roundGroups = extractRoundGroups(messages)
  const detectedTypes = extractDetectedBugTypes(messages)
  const strategyLabel = resolveStrategy(entry, messages)

  const bugRound = roundGroups.find((r) => r.bugFound !== null)
  const totalRounds = roundGroups.length
  const configuredRounds = entry.rounds ?? totalRounds

  if (entry.bugFound === true) {
    const bugType = detectedTypes.length > 0
      ? detectedTypes.join(', ').replace(/_/g, ' ')
      : 'a concurrency bug'
    const roundInfo = bugRound
      ? `on round ${bugRound.round} of ${bugRound.total}`
      : totalRounds > 0
        ? `across ${totalRounds} round${totalRounds !== 1 ? 's' : ''}`
        : 'during analysis'
    const confidence = bugRound?.prediction
      ? ` with ${Math.round(bugRound.prediction.confidence * 100)}% confidence`
      : ''

    return `ConcurrencyAgent detected ${bugType} in ${entry.fileName} using ${strategyLabel}. The bug was confirmed ${roundInfo}${confidence}.`
  }

  if (entry.bugFound === false) {
    const roundText = totalRounds > 0
      ? `${totalRounds} round${totalRounds !== 1 ? 's' : ''}`
      : `${configuredRounds} round${configuredRounds !== 1 ? 's' : ''}`
    return `ConcurrencyAgent found no bugs in ${entry.fileName} after ${roundText} using ${strategyLabel}. The file appears clean.`
  }

  // Inconclusive
  if (totalRounds === 0) {
    return `ConcurrencyAgent attempted detection on ${entry.fileName} using ${strategyLabel} but no rounds completed. Check that Docker is running and the pipeline tools are available.`
  }
  const roundText = `${totalRounds} round${totalRounds !== 1 ? 's' : ''}`
  return `ConcurrencyAgent ran ${roundText} on ${entry.fileName} using ${strategyLabel}. The result was inconclusive — check the full report for details.`
}
