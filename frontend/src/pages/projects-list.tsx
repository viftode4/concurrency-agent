import { PageLayout } from '@/components/nav/page-layout'
import { useSuitesQuery } from '@/hooks/queries'
import { navigate } from '@/hooks/use-hash-router'

export function ProjectsListPage() {
  const { data: suites, isLoading } = useSuitesQuery()

  return (
    <PageLayout>
      <h1 className="text-lg font-semibold text-[#e6edf3] mb-4">Projects</h1>

      {isLoading && <p className="text-sm text-[#8b949e]">Loading projects...</p>}

      {suites && (
        <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#21262d]">
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Name</th>
                <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Files</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(suites).map(([name, files]) => (
                <tr
                  key={name}
                  className="border-b border-[#21262d]/30 hover:bg-[#1c2128] cursor-pointer"
                  onClick={() => navigate(`/projects/${encodeURIComponent(name)}`)}
                >
                  <td className="px-3 py-2 text-[#e6edf3] font-medium">{name}</td>
                  <td className="px-3 py-2 text-[#8b949e]">{files.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </PageLayout>
  )
}
