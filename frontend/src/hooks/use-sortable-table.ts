import { useMemo, useState } from 'react'

type SortDir = 'asc' | 'desc' | null

interface SortState<K> {
  key: K | null
  dir: SortDir
}

export function useSortableTable<T>(data: T[], defaultSort?: { key: keyof T; dir: SortDir }) {
  const [sort, setSort] = useState<SortState<keyof T>>({
    key: defaultSort?.key ?? null,
    dir: defaultSort?.dir ?? null,
  })

  const toggleSort = (key: keyof T) => {
    setSort(prev => {
      if (prev.key !== key) return { key, dir: 'asc' }
      if (prev.dir === 'asc') return { key, dir: 'desc' }
      if (prev.dir === 'desc') return { key: null, dir: null }
      return { key, dir: 'asc' }
    })
  }

  const sorted = useMemo(() => {
    if (!sort.key || !sort.dir) return data
    return [...data].sort((a, b) => {
      const av = a[sort.key!]
      const bv = b[sort.key!]
      if (av == null || bv == null) return 0
      const cmp = av < bv ? -1 : av > bv ? 1 : 0
      return sort.dir === 'asc' ? cmp : -cmp
    })
  }, [data, sort.key, sort.dir])

  return { sorted, sort, toggleSort }
}
