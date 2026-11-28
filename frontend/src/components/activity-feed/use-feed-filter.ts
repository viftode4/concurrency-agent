import { useState, useMemo, useCallback } from 'react'
import type { WsMessage } from '@/types/ws'
import { getSearchableText } from './feed-filter-types'

export interface FilteredItem {
  msg: WsMessage
  originalIndex: number
}

export function useFeedFilter(messages: WsMessage[]) {
  const [searchQuery, setSearchQuery] = useState('')
  const [disabledTypes, setDisabledTypes] = useState<Set<WsMessage['type']>>(new Set())

  const filteredMessages = useMemo<FilteredItem[]>(() => {
    const query = searchQuery.toLowerCase()
    const result: FilteredItem[] = []
    for (let i = 0; i < messages.length; i++) {
      const msg = messages[i]
      if (disabledTypes.has(msg.type)) continue
      if (query && !getSearchableText(msg).toLowerCase().includes(query)) continue
      result.push({ msg, originalIndex: i })
    }
    return result
  }, [messages, searchQuery, disabledTypes])

  const hiddenCount = messages.length - filteredMessages.length

  const toggleGroup = useCallback((types: WsMessage['type'][]) => {
    setDisabledTypes((prev) => {
      const next = new Set(prev)
      const allDisabled = types.every((t) => next.has(t))
      if (allDisabled) {
        types.forEach((t) => next.delete(t))
      } else {
        types.forEach((t) => next.add(t))
      }
      return next
    })
  }, [])

  const clearFilters = useCallback(() => {
    setSearchQuery('')
    setDisabledTypes(new Set())
  }, [])

  const hasActiveFilters = searchQuery !== '' || disabledTypes.size > 0

  return {
    searchQuery,
    setSearchQuery,
    disabledTypes,
    filteredMessages,
    hiddenCount,
    toggleGroup,
    clearFilters,
    hasActiveFilters,
  }
}
