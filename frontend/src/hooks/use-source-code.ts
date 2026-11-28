import { useCallback } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useSourceQuery } from '@/hooks/queries'
import { useQueryClient } from '@tanstack/react-query'
import { fetchSource } from '@/lib/api'

export function useSourceCode() {
  const selectedFile = useAppStore((s) => s.selectedFile)
  const currentSource = useAppStore((s) => s.currentSource)
  const currentFileName = useAppStore((s) => s.currentFileName)
  const queryClient = useQueryClient()

  // Keep the source query warm for caching
  useSourceQuery(selectedFile)

  const selectFile = useCallback(
    async (path: string) => {
      // Check TanStack Query cache first
      const cached = queryClient.getQueryData<{ source: string; name: string }>(['source', path])
      if (cached) {
        useAppStore.getState().selectFile(path, cached.source, cached.name)
        return
      }

      const data = await queryClient.fetchQuery({
        queryKey: ['source', path],
        queryFn: () => fetchSource(path),
      })
      useAppStore.getState().selectFile(path, data.source, data.name)
    },
    [queryClient],
  )

  return {
    source: currentSource,
    fileName: currentFileName,
    selectedFile,
    selectFile,
  }
}
