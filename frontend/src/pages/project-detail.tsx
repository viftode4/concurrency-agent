import { PageLayout } from '@/components/nav/page-layout'
import { useSuitesQuery } from '@/hooks/queries'
import { navigate } from '@/hooks/use-hash-router'

interface Props {
  projectId: string
}

export function ProjectDetailPage({ projectId }: Props) {
  const { data: suites } = useSuitesQuery()
  const files = suites?.[projectId] ?? []

  return (
    <PageLayout>
      <div className="text-xs text-[#8b949e] mb-1">
        <span className="cursor-pointer hover:text-[#e6edf3]" onClick={() => navigate('/projects')}>Projects</span>
        {' / '}
        <span className="text-[#e6edf3]">{projectId}</span>
      </div>
      <h1 className="text-lg font-semibold text-[#e6edf3] mb-4">{projectId}</h1>

      <div className="bg-[#161b22] border border-[#21262d] rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[#21262d]">
              <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">File</th>
              <th className="text-left px-3 py-2 text-[11px] text-[#8b949e] font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {files.map((f) => (
              <tr key={f.path} className="border-b border-[#21262d]/30 hover:bg-[#1c2128]">
                <td className="px-3 py-2 font-mono text-xs text-[#e6edf3]">{f.name}</td>
                <td className="px-3 py-2">
                  <button
                    onClick={() => navigate(`/scans`)}
                    className="text-xs text-[#8b949e] hover:text-[#e6edf3] px-2 py-0.5 border border-[#21262d] rounded"
                  >
                    View scans
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PageLayout>
  )
}
