import { useCallback, useRef } from 'react'
import { useAppStore } from '@/stores/app-store'
import type { WsMessage } from '@/types/ws'
import { fireWsToast } from '@/components/toasts/toast-config'
import { toast } from 'sonner'

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const startTimeRef = useRef(0)
  const sessionIdRef = useRef<string | null>(null)
  const isRunning = useAppStore((s) => s.activeRun !== null)

  const connect = useCallback(
    (endpoint: string, params: Record<string, unknown>): string => {
      if (wsRef.current) {
        wsRef.current.close()
      }

      // Create session ID upfront so caller can navigate to it immediately
      const sessionId = crypto.randomUUID()
      sessionIdRef.current = sessionId

      useAppStore.getState().startRun()
      startTimeRef.current = Date.now()

      // Create a placeholder session entry immediately (marked as running)
      useAppStore.getState().addSession({
        id: sessionId,
        path: String(params.path ?? ''),
        fileName: String(params.path ?? '').split('/').pop() ?? '',
        action: endpoint.includes('ordering')
          ? 'ordering'
          : endpoint.includes('repair')
            ? 'repair'
            : 'detect',
        mode: String(params.mode ?? ''),
        bugFound: null,
        timestamp: Date.now(),
        elapsed: 0,
      })

      const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(`${protocol}//${location.host}${endpoint}`)
      wsRef.current = ws

      ws.onopen = () => {
        ws.send(JSON.stringify(params))
        useAppStore.getState().setWsConnected(true)
      }

      ws.onmessage = (e) => {
        const msg: WsMessage = JSON.parse(e.data)
        const store = useAppStore.getState()

        store.addWsMessage(msg)
        fireWsToast(msg)

        if (msg.type === 'hint') {
          store.highlightLine(msg.line, {
            cls: 'hl-hint',
            annotation: `${msg.action} (${msg.thread})`,
          })
        }

        if (msg.type === 'bug_found') {
          store.highlightLine(0, { cls: 'hl-bug', annotation: msg.data })
        }

        if (msg.type === 'prob_prediction') {
          for (const dist of msg.scheduler_distributions) {
            const threads = dist.thread_weights.map((w) => `${w.thread_id}:${(w.probability * 100).toFixed(0)}%`).join(' ')
            store.highlightLine(dist.line_number, {
              cls: 'hl-prob',
              annotation: `[${threads}] ${dist.sync_point}`,
            })
          }
          for (const d of msg.delay_distributions) {
            store.highlightLine(d.line_number, {
              cls: 'hl-prob',
              annotation: `delay p=${(d.prob_inject * 100).toFixed(0)}% ~${d.mean_us.toFixed(0)}\u00b5s`,
            })
          }
        }

        if (msg.type === 'done') {
          wsRef.current = null
          const elapsed = (Date.now() - startTimeRef.current) / 1000

          // IMPORTANT: capture messages and result BEFORE endRun clears activeRun
          const activeMessages = [...(store.activeRun?.messages ?? [])]
          const lastResult = store.activeRun?.lastResult ?? null
          const hasBug = activeMessages.some((m) => m.type === 'bug_found')
          const hasNoBug = activeMessages.some((m) => m.type === 'no_bug')

          // Update the session entry with all accumulated data
          store.updateSessionDirect(sessionId, {
            elapsed,
            messages: activeMessages,
            result: lastResult ?? undefined,
            bugFound: hasBug ? true : hasNoBug ? false : null,
            source: store.currentSource,
          })
          store.endRun()
          store.setCompletedRunId(sessionId)
        }
      }

      ws.onerror = () => {
        toast.error('WebSocket connection error')
        useAppStore.getState().setWsConnected(false)
        useAppStore.getState().endRun()
        wsRef.current = null
      }

      ws.onclose = (event) => {
        useAppStore.getState().setWsConnected(false)
        if (event.code !== 1000) {
          toast.error('Connection lost unexpectedly')
        }
        if (wsRef.current === ws) {
          useAppStore.getState().endRun()
          wsRef.current = null
        }
      }

      return sessionId
    },
    [],
  )

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
  }, [])

  return {
    connect,
    disconnect,
    isRunning,
  }
}
