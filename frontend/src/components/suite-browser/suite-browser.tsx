import { useSuitesQuery } from '@/hooks/queries'
import { SuiteGroup } from '@/components/suite-browser/suite-group'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyState } from '@/components/ui/empty-state'
import { FolderOpen } from 'lucide-react'

export function SuiteBrowser() {
  const { data: suites, isLoading } = useSuitesQuery()
  const entries = Object.entries(suites ?? {})

  if (isLoading) {
    return (
      <div className="space-y-3 p-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-5 w-32" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
          </div>
        ))}
      </div>
    )
  }

  if (entries.length === 0) {
    return (
      <EmptyState
        icon={FolderOpen}
        title="No suites loaded"
        description="No benchmark suites were found"
      />
    )
  }

  return (
    <div className="overflow-y-auto flex-1 py-1">
      {entries.map(([name, files]) => (
        <SuiteGroup key={name} name={name} files={files} />
      ))}
    </div>
  )
}
