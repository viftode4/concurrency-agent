import { Search, X, Filter } from 'lucide-react'
import { FILTER_GROUPS } from './feed-filter-types'
import type { WsMessage } from '@/types/ws'

const ACTIVE_CLASSES: Record<string, string> = {
  warning: 'border-warning/40 text-warning bg-warning/10',
  accent: 'border-accent/40 text-accent bg-accent/10',
  'text-dim': 'border-text-dim/40 text-text-dim bg-text-dim/10',
}

interface FeedFiltersProps {
  searchQuery: string
  setSearchQuery: (q: string) => void
  disabledTypes: Set<WsMessage['type']>
  toggleGroup: (types: WsMessage['type'][]) => void
  hiddenCount: number
  hasActiveFilters: boolean
  clearFilters: () => void
}

export function FeedFilters({
  searchQuery,
  setSearchQuery,
  disabledTypes,
  toggleGroup,
  hiddenCount,
  hasActiveFilters,
  clearFilters,
}: FeedFiltersProps) {
  return (
    <div className="px-3 pt-2 pb-2 border-b border-border space-y-2 flex-shrink-0">
      {/* Search input */}
      <div className="relative">
        <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-dim" />
        <input
          type="text"
          aria-label="Search activity messages"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search messages..."
          className="w-full bg-bg border border-border rounded-md text-xs text-text-primary placeholder:text-text-dim pl-7 pr-7 py-1.5 outline-none focus:border-accent transition-colors"
        />
        {searchQuery && (
          <button
            onClick={() => setSearchQuery('')}
            className="absolute right-2 top-1/2 -translate-y-1/2 text-text-dim hover:text-text-primary"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {/* Group chips + clear */}
      <div className="flex items-center gap-1.5 flex-wrap">
        {FILTER_GROUPS.map((group) => {
          const allDisabled = group.types.every((t) => disabledTypes.has(t))
          return (
            <button
              key={group.label}
              onClick={() => toggleGroup(group.types)}
              className={`px-2 py-0.5 rounded-full text-[10px] font-medium border transition-colors ${
                allDisabled
                  ? 'border-border text-text-dim bg-transparent'
                  : ACTIVE_CLASSES[group.color]
              }`}
            >
              {group.label}
            </button>
          )
        })}

        <div className="flex-1" />

        {hasActiveFilters && (
          <button
            onClick={clearFilters}
            className="text-[10px] text-accent hover:underline"
          >
            Clear all
          </button>
        )}
      </div>

      {/* Hidden count */}
      {hiddenCount > 0 && (
        <div className="flex items-center gap-1 text-[10px] text-text-dim">
          <Filter className="w-3 h-3" />
          <span>{hiddenCount} message{hiddenCount !== 1 ? 's' : ''} hidden</span>
        </div>
      )}
    </div>
  )
}
