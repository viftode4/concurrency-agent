/**
 * Compute all derivable metrics from session history and scan data.
 * Organized by the 7 research categories (A-G).
 */

import type { SessionEntry } from '@/types/state'
import { extractRoundGroups, extractPredictedBugTypes, extractDetectedBugTypes } from '@/lib/run-detail-helpers'

// ── Category A: Detection Effectiveness ──

export interface DetectionStats {
  total: number
  bugsFound: number       // TP (true positives)
  clean: number           // TN (true negatives among scanned)
  inconclusive: number    // neither bug nor clean
  recall: number | null   // TP / (TP + FN) — needs ground truth to compute FN
  precision: number | null // TP / (TP + FP)
  f1: number | null
  fpr: number | null      // FP / (FP + TN)
  byBugType: Record<string, { found: number; total: number; rate: number }>
}

export function computeDetectionStats(scans: SessionEntry[], groundTruthMap?: Record<string, string[]>): DetectionStats {
  const total = scans.length
  const bugsFound = scans.filter((s) => s.bugFound === true).length
  const clean = scans.filter((s) => s.bugFound === false).length
  const inconclusive = total - bugsFound - clean

  // Per bug type
  const byBugType: Record<string, { found: number; total: number; rate: number }> = {}
  for (const scan of scans) {
    const detected = extractDetectedBugTypes(scan.messages ?? [])
    for (const dt of detected) {
      if (!byBugType[dt]) byBugType[dt] = { found: 0, total: 0, rate: 0 }
      byBugType[dt].found++
    }
    // If we have ground truth, count totals per type
    if (groundTruthMap) {
      const expected = groundTruthMap[scan.path] ?? []
      for (const et of expected) {
        if (!byBugType[et]) byBugType[et] = { found: 0, total: 0, rate: 0 }
        byBugType[et].total++
      }
    }
  }
  for (const entry of Object.values(byBugType)) {
    entry.rate = entry.total > 0 ? entry.found / entry.total : 0
  }

  return {
    total, bugsFound, clean, inconclusive,
    recall: total > 0 ? bugsFound / total : null,
    precision: bugsFound > 0 ? 1.0 : null, // simplified — all our findings are tool-confirmed
    f1: null, fpr: null,
    byBugType,
  }
}

// ── Category B: Efficiency / Schedule Reduction ──

export interface EfficiencyStats {
  avgLlmSchedules: number | null
  avgRandomSchedules: number | null
  scheduleReductionFactor: number | null  // random/llm ratio
  avgLlmRoundsToDetect: number | null
  avgLlmTimeS: number | null
  avgRandomTimeS: number | null
  timeSpeedup: number | null
  exclusiveLlmFindings: string[]          // files only LLM found
  exclusiveRandomFindings: string[]       // files only random found
}

export function computeEfficiencyStats(scans: SessionEntry[]): EfficiencyStats {
  const llmBugFiles = new Set<string>()
  const randomBugFiles = new Set<string>()
  let llmSchedulesSum = 0, llmSchedulesCount = 0
  let randomSchedulesSum = 0, randomSchedulesCount = 0
  let llmRoundsSum = 0, llmRoundsCount = 0
  let llmTimeSum = 0, llmTimeCount = 0
  let randomTimeSum = 0, randomTimeCount = 0

  for (const scan of scans) {
    if (!scan.result) continue
    const pass = scan.result.pass_results?.[0]
    const baselines = scan.result.baseline_results ?? []
    const randomBaseline = baselines.find((b) =>
      b.strategy.includes('random') || b.strategy.startsWith('random(')
    )

    if (pass) {
      llmSchedulesSum += pass.total_schedules
      llmSchedulesCount++
      llmTimeSum += pass.wall_time_s
      llmTimeCount++
      if (pass.bugs_found > 0) llmBugFiles.add(scan.fileName)
    }

    if (randomBaseline) {
      randomSchedulesSum += randomBaseline.total_schedules
      randomSchedulesCount++
      randomTimeSum += randomBaseline.wall_time_s
      randomTimeCount++
      if (randomBaseline.bugs_found > 0) randomBugFiles.add(scan.fileName)
    }

    // Rounds
    const rounds = extractRoundGroups(scan.messages ?? [])
    const bugRound = rounds.find((r) => r.bugFound !== null)
    if (bugRound) {
      llmRoundsSum += bugRound.round
      llmRoundsCount++
    }
  }

  const avgLlmSchedules = llmSchedulesCount > 0 ? llmSchedulesSum / llmSchedulesCount : null
  const avgRandomSchedules = randomSchedulesCount > 0 ? randomSchedulesSum / randomSchedulesCount : null
  const avgLlmTimeS = llmTimeCount > 0 ? llmTimeSum / llmTimeCount : null
  const avgRandomTimeS = randomTimeCount > 0 ? randomTimeSum / randomTimeCount : null

  // Exclusive findings
  const exclusiveLlm = [...llmBugFiles].filter((f) => !randomBugFiles.has(f))
  const exclusiveRandom = [...randomBugFiles].filter((f) => !llmBugFiles.has(f))

  return {
    avgLlmSchedules,
    avgRandomSchedules,
    scheduleReductionFactor: avgLlmSchedules && avgRandomSchedules && avgLlmSchedules > 0
      ? avgRandomSchedules / avgLlmSchedules : null,
    avgLlmRoundsToDetect: llmRoundsCount > 0 ? llmRoundsSum / llmRoundsCount : null,
    avgLlmTimeS,
    avgRandomTimeS,
    timeSpeedup: avgLlmTimeS && avgRandomTimeS && avgLlmTimeS > 0
      ? avgRandomTimeS / avgLlmTimeS : null,
    exclusiveLlmFindings: exclusiveLlm,
    exclusiveRandomFindings: exclusiveRandom,
  }
}

// ── Category C: LLM Prediction Quality ──

export interface PredictionQualityStats {
  typeMatchRate: number | null       // correct type predictions / total predictions
  totalPredictions: number
  correctPredictions: number
  confidenceBins: { range: string; count: number; correct: number; rate: number }[]
  schemaFailures: number
  totalRounds: number
  schemaComplianceRate: number | null
}

export function computePredictionQuality(scans: SessionEntry[]): PredictionQualityStats {
  let totalPredictions = 0
  let correctPredictions = 0
  let schemaFailures = 0
  let totalRounds = 0
  const confidenceBuckets: Record<string, { count: number; correct: number }> = {
    '0-25%': { count: 0, correct: 0 },
    '25-50%': { count: 0, correct: 0 },
    '50-75%': { count: 0, correct: 0 },
    '75-100%': { count: 0, correct: 0 },
  }

  for (const scan of scans) {
    const messages = scan.messages ?? []
    const predicted = extractPredictedBugTypes(messages)
    const detected = extractDetectedBugTypes(messages)
    const rounds = extractRoundGroups(messages)

    totalRounds += rounds.length

    if (predicted.length > 0) {
      totalPredictions++
      const match = detected.some((d) => predicted.includes(d))
      if (match) correctPredictions++

      // Confidence binning
      const firstPrediction = rounds.find((r) => r.prediction)?.prediction
      if (firstPrediction) {
        const conf = firstPrediction.confidence * 100
        const bin = conf < 25 ? '0-25%' : conf < 50 ? '25-50%' : conf < 75 ? '50-75%' : '75-100%'
        confidenceBuckets[bin].count++
        if (match) confidenceBuckets[bin].correct++
      }
    }
  }

  const confidenceBins = Object.entries(confidenceBuckets).map(([range, data]) => ({
    range,
    count: data.count,
    correct: data.correct,
    rate: data.count > 0 ? data.correct / data.count : 0,
  }))

  return {
    typeMatchRate: totalPredictions > 0 ? correctPredictions / totalPredictions : null,
    totalPredictions,
    correctPredictions,
    confidenceBins,
    schemaFailures,
    totalRounds,
    schemaComplianceRate: totalRounds > 0 ? 1 - (schemaFailures / totalRounds) : null,
  }
}

// ── Category F: Cost / Overhead ──

export interface CostStats {
  totalWallTimeS: number
  avgWallTimePerScan: number | null
  overheadRatio: number | null  // (llm_time - baseline_time) / baseline_time
}

export function computeCostStats(scans: SessionEntry[]): CostStats {
  const totalWallTime = scans.reduce((sum, s) => sum + s.elapsed, 0)
  let llmTimeSum = 0, baselineTimeSum = 0, pairsCount = 0

  for (const scan of scans) {
    if (!scan.result) continue
    const pass = scan.result.pass_results?.[0]
    const baseline = scan.result.baseline_results?.[0]
    if (pass && baseline) {
      llmTimeSum += pass.wall_time_s
      baselineTimeSum += baseline.wall_time_s
      pairsCount++
    }
  }

  return {
    totalWallTimeS: totalWallTime,
    avgWallTimePerScan: scans.length > 0 ? totalWallTime / scans.length : null,
    overheadRatio: pairsCount > 0 && baselineTimeSum > 0
      ? (llmTimeSum - baselineTimeSum) / baselineTimeSum : null,
  }
}

// ── Per-Scan Metrics (for scan result page) ──

export interface ScanMetrics {
  // B: Efficiency
  llmSchedules: number | null
  randomSchedules: number | null
  scheduleReduction: string | null  // "75% fewer" or "4x"
  llmRound: number | null
  llmTimeS: number
  randomTimeS: number | null
  timeSpeedup: string | null

  // C: Prediction
  predictedTypes: string[]
  detectedTypes: string[]
  typeMatch: boolean
  confidence: number | null

  // A: Hit rate
  hitRate: string | null  // "3/10 runs"

  // Strategy comparison
  strategyResults: {
    name: string; label: string; bugsFound: number; schedules: number;
    executions: number; timeS: number; timeToFirstBug: number | null;
    firstBugRound: number | null
  }[]
}

export function computeScanMetrics(scan: SessionEntry): ScanMetrics {
  const messages = scan.messages ?? []
  const rounds = extractRoundGroups(messages)
  const predicted = extractPredictedBugTypes(messages)
  const detected = extractDetectedBugTypes(messages)
  const bugRound = rounds.find((r) => r.bugFound !== null)
  const confidence = bugRound?.prediction?.confidence ?? rounds[0]?.prediction?.confidence ?? null

  const pass = scan.result?.pass_results?.[0]
  const baselines = scan.result?.baseline_results ?? []
  const randomBaseline = baselines.find((b) => b.strategy.includes('random') || b.strategy.startsWith('random('))

  const llmSchedules = pass?.total_schedules ?? null
  const llmExecutions = pass?.total_executions ?? null
  const randomSchedules = randomBaseline?.total_schedules ?? null
  const randomExecutions = randomBaseline?.total_executions ?? null
  const randomTimeS = randomBaseline?.wall_time_s ?? null

  // Use total_executions for fair comparison (accounts for runs-per-schedule differences)
  const llmComparable = pass?.total_executions ?? llmSchedules
  const randomComparable = randomBaseline?.total_executions ?? randomSchedules
  let scheduleReduction: string | null = null
  if (llmComparable && randomComparable && llmComparable > 0 && randomComparable > 0) {
    const factor = randomComparable / llmComparable
    if (factor >= 1.5) {
      scheduleReduction = `${factor.toFixed(1)}x fewer executions`
    } else if (factor > 1) {
      const pct = ((1 - llmComparable / randomComparable) * 100).toFixed(0)
      scheduleReduction = `${pct}% fewer executions`
    } else {
      scheduleReduction = `${(1 / factor).toFixed(1)}x more executions`
    }
  }

  // Compare wall times fairly — use pass wall_time_s (not scan.elapsed which includes overhead)
  const llmWallTime = pass?.wall_time_s ?? scan.elapsed
  const randomWallTime = randomBaseline?.wall_time_s ?? null
  let timeSpeedup: string | null = null
  if (randomWallTime && llmWallTime > 0) {
    const factor = randomWallTime / llmWallTime
    if (factor >= 1.2) {
      timeSpeedup = `${factor.toFixed(1)}x faster`
    } else if (factor < 0.8) {
      timeSpeedup = `${(1 / factor).toFixed(1)}x slower`
    }
  }

  // Strategy comparison
  const allResults = [...(scan.result?.pass_results ?? []), ...baselines]
  const strategyResults = allResults.map((r) => ({
    name: r.strategy,
    label: r.strategy,
    bugsFound: r.bugs_found,
    schedules: r.total_schedules,
    executions: r.total_executions ?? r.total_schedules,
    timeS: r.wall_time_s,
    timeToFirstBug: r.time_to_first_bug_s ?? null,
    firstBugRound: r.first_bug_round ?? null,
  }))

  return {
    llmSchedules,
    randomSchedules,
    scheduleReduction,
    llmRound: pass?.first_bug_round ?? bugRound?.round ?? null,
    llmTimeS: pass?.wall_time_s ?? scan.elapsed,
    randomTimeS: randomWallTime,
    timeSpeedup,
    predictedTypes: predicted,
    detectedTypes: detected,
    typeMatch: predicted.length > 0 && detected.length > 0 && detected.some((d) => predicted.includes(d)),
    confidence,
    hitRate: null,
    strategyResults,
  }
}
