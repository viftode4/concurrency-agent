import { useEffect, useRef, useCallback } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useWebSocket } from './use-websocket'

export function useBatchRun() {
  const { connect, disconnect, isRunning } = useWebSocket()
  const batchQueue = useAppStore(s => s.batchQueue)
  const batchCurrentIndex = useAppStore(s => s.batchCurrentIndex)
  const advanceBatch = useAppStore(s => s.advanceBatch)
  const endBatch = useAppStore(s => s.endBatch)
  const startBatchStore = useAppStore(s => s.startBatch)

  const prevRunning = useRef(isRunning)
  const isBatching = batchCurrentIndex >= 0

  // When isRunning transitions from true to false during a batch, advance
  useEffect(() => {
    if (prevRunning.current && !isRunning && isBatching) {
      const timer = setTimeout(() => advanceBatch(), 300)
      return () => clearTimeout(timer)
    }
    prevRunning.current = isRunning
  }, [isRunning, isBatching, advanceBatch])

  // When batchCurrentIndex changes and we're batching, run next file
  useEffect(() => {
    if (!isBatching || batchCurrentIndex >= batchQueue.length) return
    const file = batchQueue[batchCurrentIndex]
    if (!file) return

    // Read current config from store to avoid stale closures
    const { action: act, detectMode: dm, orderingMode: om, memoryModel: mm, rounds: r, baselines: bl } =
      useAppStore.getState()

    // Select the file first (with empty source/name — will be populated)
    useAppStore.getState().selectFile(file, '', file.split('/').pop() ?? '')

    // Determine endpoint and params based on action
    const endpoint =
      act === 'detect'
        ? '/ws/run'
        : act === 'ordering'
          ? '/ws/ordering'
          : '/ws/repair'

    const params: Record<string, unknown> = { path: file }
    if (act === 'detect') {
      params.mode = dm
      if (bl) params.baselines = true
      if (['genmc', 'nidhugg'].includes(dm)) {
        params.memory_model = mm
      }
    } else if (act === 'ordering') {
      params.mode = om
      params.memory_model = mm
    } else if (act === 'repair') {
      params.memory_model = mm
    }
    params.rounds = r

    // Small delay to let file selection settle
    const timer = setTimeout(() => connect(endpoint, params), 100)
    return () => clearTimeout(timer)
  }, [batchCurrentIndex, isBatching, batchQueue, connect])

  const startBatch = useCallback(
    (files: string[]) => {
      startBatchStore(files)
    },
    [startBatchStore],
  )

  const cancelBatch = useCallback(() => {
    disconnect()
    endBatch()
  }, [disconnect, endBatch])

  return {
    startBatch,
    cancelBatch,
    isBatching,
    batchCurrentIndex,
    batchTotal: batchQueue.length,
  }
}
