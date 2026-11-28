import { useAppStore } from '@/stores/app-store'
import { usePromptQuery } from '@/hooks/queries'
import { Skeleton } from '@/components/ui/skeleton'

export function PromptViewer() {
  const selectedFile = useAppStore((s) => s.selectedFile)
  const action = useAppStore((s) => s.action)
  const detectMode = useAppStore((s) => s.detectMode)

  // Map action + sub-mode to the actual prompt mode the backend expects
  const mode =
    action === 'detect'
      ? detectMode  // tsan, unified, controlled, genmc, nidhugg
      : action === 'ordering'
        ? 'ordering'
        : 'repair'

  const { data: prompt, isLoading, error, refetch } = usePromptQuery(selectedFile, mode)

  if (!selectedFile) {
    return (
      <div className="flex items-center justify-center h-full text-text-dim text-sm">
        Select a file to view the LLM prompt
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="flex flex-col h-full">
        <div className="flex items-center gap-3 px-4 py-2 border-b border-border">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-4 w-20" />
        </div>
        <div className="space-y-2 p-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-4" style={{ width: `${Math.random() * 40 + 50}%` }} />
          ))}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-3">
        <span className="text-danger text-sm">
          Error loading prompt: {error instanceof Error ? error.message : 'Unknown error'}
        </span>
        <button
          onClick={() => refetch()}
          className="px-3 py-1.5 rounded-md bg-accent text-white text-xs font-medium hover:bg-accent/90 transition-colors"
        >
          Retry
        </button>
      </div>
    )
  }

  if (!prompt) return null

  return (
    <div className="flex flex-col h-full">
      {/* Stats bar */}
      <div className="flex items-center gap-3 px-4 py-2 border-b border-border text-xs text-text-dim font-mono">
        <span>{prompt.label}</span>
        <span className="text-border">|</span>
        <span>{prompt.line_count} lines</span>
        <span className="text-border">|</span>
        <span>{prompt.char_count.toLocaleString()} chars</span>
        {prompt.was_preprocessed && (
          <>
            <span className="text-border">|</span>
            <span className="text-warning">preprocessed</span>
          </>
        )}
      </div>

      {/* Prompt text */}
      <pre className="font-mono text-xs whitespace-pre-wrap p-4 flex-1 overflow-y-auto text-text-primary">
        {prompt.prompt}
      </pre>
    </div>
  )
}
