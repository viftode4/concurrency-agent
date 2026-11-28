import { RunToolbar } from '@/components/run-toolbar/run-toolbar'
import { VerdictBar } from '@/components/toolbar/verdict-bar'
import { CodeViewer } from '@/components/code-viewer/code-viewer'
import { ActivityFeed } from '@/components/activity-feed/activity-feed'
import { BottomDrawer } from '@/components/bottom-drawer/bottom-drawer'
import { ResizeHandle } from '@/components/ui/resize-handle'
import { useResizable } from '@/hooks/use-resizable'

export function MainLayout() {
  const { size: activityWidth, handleProps: activityHandleProps } = useResizable({
    storageKey: 'activity-width',
    defaultSize: 380,
    minSize: 280,
    maxSize: 600,
    direction: 'horizontal',
    edge: 'start',
  })

  const { size: drawerHeight, handleProps: drawerHandleProps } = useResizable({
    storageKey: 'drawer-height',
    defaultSize: 250,
    minSize: 150,
    maxSize: 500,
    direction: 'vertical',
    edge: 'start',
  })

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <RunToolbar />
      <VerdictBar />

      <div className="flex-1 flex flex-row overflow-hidden">
        <CodeViewer />
        <ResizeHandle orientation="horizontal" handleProps={activityHandleProps} />
        <ActivityFeed width={activityWidth} />
      </div>

      <ResizeHandle orientation="vertical" handleProps={drawerHandleProps} />
      <BottomDrawer height={drawerHeight} />
    </div>
  )
}
