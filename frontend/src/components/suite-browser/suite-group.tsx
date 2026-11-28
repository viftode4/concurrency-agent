import { useState } from 'react'
import { useAppStore } from '@/stores/app-store'
import { useSourceCode } from '@/hooks/use-source-code'
import { FileButton } from '@/components/suite-browser/file-button'
import { ChevronRight, Folder, FolderOpen, Check } from 'lucide-react'
import { cn } from '@/lib/utils'

interface SuiteGroupProps {
  name: string
  files: { name: string; path: string }[]
}

export function SuiteGroup({ name, files }: SuiteGroupProps) {
  const [open, setOpen] = useState(true)
  const selectedFile = useAppStore((s) => s.selectedFile)
  const sessionHistory = useAppStore((s) => s.sessionHistory)
  const selectedFiles = useAppStore((s) => s.selectedFiles)
  const toggleFileSelection = useAppStore((s) => s.toggleFileSelection)
  const selectAllInSuite = useAppStore((s) => s.selectAllInSuite)
  const { selectFile } = useSourceCode()

  const filePaths = files.map((f) => f.path)
  const allSelected = filePaths.length > 0 && filePaths.every((p) => selectedFiles.has(p))
  const someSelected = filePaths.some((p) => selectedFiles.has(p))

  const getStatus = (path: string): 'bug' | 'clean' | null => {
    const entry = sessionHistory.find((e) => e.path === path)
    if (!entry) return null
    if (entry.bugFound === true) return 'bug'
    if (entry.bugFound === false) return 'clean'
    return null
  }

  return (
    <div className="mb-1">
      <div className="flex items-center gap-1 px-3 py-1.5">
        <button
          onClick={(e) => { e.stopPropagation(); selectAllInSuite(filePaths) }}
          className={cn(
            'w-4 h-4 rounded border flex items-center justify-center shrink-0',
            allSelected
              ? 'bg-accent border-accent'
              : someSelected
                ? 'bg-accent/40 border-accent'
                : 'border-border hover:border-text-dim',
          )}
        >
          {(allSelected || someSelected) && <Check className="w-3 h-3 text-white" />}
        </button>
        <button
          onClick={() => setOpen(!open)}
          className="flex-1 flex items-center gap-1.5 text-xs font-semibold text-text-dim hover:text-text-primary transition-colors cursor-pointer"
        >
          <ChevronRight className={`w-3 h-3 transition-transform ${open ? 'rotate-90' : ''}`} />
          {open ? (
            <FolderOpen className="w-3.5 h-3.5 text-text-dim" />
          ) : (
            <Folder className="w-3.5 h-3.5 text-text-dim" />
          )}
          <span className="flex-1 text-left truncate">{name}</span>
          <span className="text-[10px] text-text-dim/60">{files.length}</span>
        </button>
      </div>

      {open && (
        <div className="ml-2 flex flex-col gap-px">
          {files.map((file) => (
            <FileButton
              key={file.path}
              name={file.name}
              path={file.path}
              isActive={selectedFile === file.path}
              status={getStatus(file.path)}
              selected={selectedFiles.has(file.path)}
              onToggleSelect={() => toggleFileSelection(file.path)}
              onClick={() => selectFile(file.path)}
            />
          ))}
        </div>
      )}
    </div>
  )
}
