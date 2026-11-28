interface ResizeHandleProps {
  orientation: 'horizontal' | 'vertical'
  handleProps: Record<string, unknown>
}

export function ResizeHandle({ orientation, handleProps }: ResizeHandleProps) {
  const isHorizontal = orientation === 'horizontal'

  return (
    <div
      {...handleProps}
      role="separator"
      tabIndex={0}
      aria-orientation={isHorizontal ? 'vertical' : 'horizontal'}
      className={`group relative flex-shrink-0 ${
        isHorizontal
          ? 'w-2 cursor-col-resize flex items-center justify-center'
          : 'h-2 cursor-row-resize flex items-center justify-center'
      }`}
    >
      <div
        className={`bg-transparent group-hover:bg-text-dim group-active:bg-accent transition-colors ${
          isHorizontal ? 'w-px h-8' : 'h-px w-8'
        }`}
      />
    </div>
  )
}
