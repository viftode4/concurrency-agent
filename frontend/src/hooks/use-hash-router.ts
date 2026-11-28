import { useCallback, useSyncExternalStore } from 'react'

export type Route =
  | { page: 'dashboard' }
  | { page: 'projects' }
  | { page: 'project-detail'; projectId: string }
  | { page: 'scans' }
  | { page: 'scan-result'; scanId: string }
  | { page: 'run-detail'; sessionId: string } // legacy compat

function parseHash(hash: string): Route {
  const cleaned = hash.replace(/^#\/?/, '')

  // /projects/:id
  const projectMatch = cleaned.match(/^projects\/(.+)$/)
  if (projectMatch) return { page: 'project-detail', projectId: decodeURIComponent(projectMatch[1]) }

  // /projects
  if (cleaned === 'projects') return { page: 'projects' }

  // /scans/:id
  const scanMatch = cleaned.match(/^scans\/(.+)$/)
  if (scanMatch) return { page: 'scan-result', scanId: scanMatch[1] }

  // /scans
  if (cleaned === 'scans') return { page: 'scans' }

  // /run/:id (legacy)
  const runMatch = cleaned.match(/^run\/(.+)$/)
  if (runMatch) return { page: 'scan-result', scanId: runMatch[1] }

  // default
  return { page: 'dashboard' }
}

function getSnapshot(): string {
  return window.location.hash
}

function subscribe(cb: () => void): () => void {
  window.addEventListener('hashchange', cb)
  return () => window.removeEventListener('hashchange', cb)
}

export function navigate(path: string) {
  window.location.hash = path
}

export function useHashRouter(): Route {
  const hash = useSyncExternalStore(subscribe, getSnapshot)
  return parseHash(hash)
}

export function useNavigate() {
  return useCallback((path: string) => {
    window.location.hash = path
  }, [])
}
