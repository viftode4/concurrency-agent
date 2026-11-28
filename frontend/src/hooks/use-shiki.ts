import { useEffect, useState } from 'react'
import { type Highlighter } from 'shiki'
import { getHighlighter } from '@/lib/shiki'

export function useShiki() {
  const [highlighter, setHighlighter] = useState<Highlighter | null>(null)

  useEffect(() => {
    getHighlighter().then(setHighlighter)
  }, [])

  return { highlighter, isReady: highlighter !== null }
}
