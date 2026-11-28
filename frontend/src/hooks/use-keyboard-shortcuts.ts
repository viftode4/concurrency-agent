import { useEffect } from 'react'

export function useKeyboardShortcuts(
  onRun: () => void,
  onDisconnect: () => void,
) {
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      // Skip when focus is in form elements
      const tag = (e.target as HTMLElement).tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return

      // Ctrl+Enter or Cmd+Enter — trigger run
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault()
        onRun()
        return
      }

      // Escape — disconnect
      if (e.key === 'Escape') {
        e.preventDefault()
        onDisconnect()
        return
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onRun, onDisconnect])
}
