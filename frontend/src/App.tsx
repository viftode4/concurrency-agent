import { Toaster } from 'sonner'
import { NavBar } from '@/components/nav/nav-bar'
import { NewScanDialog } from '@/components/scan/new-scan-dialog'
import { ErrorBoundary } from '@/components/ui/error-boundary'
import { useHashRouter } from '@/hooks/use-hash-router'

// Pages
import { DashboardPage } from '@/pages/dashboard'
import { ProjectsListPage } from '@/pages/projects-list'
import { ProjectDetailPage } from '@/pages/project-detail'
import { ScansListPage } from '@/pages/scans-list'
import { ScanResultPage } from '@/pages/scan-result'

const toastStyle = {
  background: '#161b22',
  border: '1px solid #21262d',
  color: '#e6edf3',
}

function Router() {
  const route = useHashRouter()

  switch (route.page) {
    case 'dashboard':
      return <DashboardPage />
    case 'projects':
      return <ProjectsListPage />
    case 'project-detail':
      return <ProjectDetailPage projectId={route.projectId} />
    case 'scans':
      return <ScansListPage />
    case 'scan-result':
      return <ScanResultPage scanId={route.scanId} />
    case 'run-detail':
      // Legacy compat — redirect to scan result
      return <ScanResultPage scanId={route.sessionId} />
    default:
      return <DashboardPage />
  }
}

function App() {
  return (
    <ErrorBoundary>
      <Toaster richColors position="top-right" toastOptions={{ style: toastStyle }} />
      <div className="flex flex-col h-screen bg-[#0f1115]">
        <NavBar />
        <Router />
        <NewScanDialog />
      </div>
    </ErrorBoundary>
  )
}

export default App
