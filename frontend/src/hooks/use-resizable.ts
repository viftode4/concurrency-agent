import { useState, useRef, useCallback, useMemo } from 'react'

interface UseResizableOptions {
  storageKey: string
  defaultSize: number
  minSize: number
  maxSize: number
  direction: 'horizontal' | 'vertical'
  edge: 'end' | 'start'
}

export function useResizable({
  storageKey,
  defaultSize,
  minSize,
  maxSize,
  direction,
  edge,
}: UseResizableOptions) {
  const [size, setSize] = useState(() => {
    const stored = localStorage.getItem(storageKey)
    if (stored) {
      const parsed = Number(stored)
      if (!isNaN(parsed) && parsed >= minSize && parsed <= maxSize) return parsed
    }
    return defaultSize
  })

  const dragRef = useRef<{ startPos: number; startSize: number } | null>(null)
  const sizeRef = useRef(size)
  sizeRef.current = size

  const onMouseDown = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault()
      const startPos = direction === 'horizontal' ? e.clientX : e.clientY
      dragRef.current = { startPos, startSize: sizeRef.current }

      const cursorClass = direction === 'horizontal' ? 'resizing' : 'resizing-vertical'
      document.body.classList.add(cursorClass)

      const onMouseMove = (ev: MouseEvent) => {
        if (!dragRef.current) return
        const currentPos = direction === 'horizontal' ? ev.clientX : ev.clientY
        const delta = currentPos - dragRef.current.startPos
        // 'end' edge: dragging right/down increases size
        // 'start' edge: dragging right/down decreases size
        const multiplier = edge === 'end' ? 1 : -1
        const newSize = Math.min(maxSize, Math.max(minSize, dragRef.current.startSize + delta * multiplier))
        setSize(newSize)
      }

      const onMouseUp = () => {
        document.removeEventListener('mousemove', onMouseMove)
        document.removeEventListener('mouseup', onMouseUp)
        document.body.classList.remove(cursorClass)
        dragRef.current = null
        // Persist after drag ends
        setSize((current) => {
          localStorage.setItem(storageKey, String(current))
          return current
        })
      }

      document.addEventListener('mousemove', onMouseMove)
      document.addEventListener('mouseup', onMouseUp)
    },
    [direction, edge, minSize, maxSize, storageKey],
  )

  const onDoubleClick = useCallback(() => {
    setSize(defaultSize)
    localStorage.setItem(storageKey, String(defaultSize))
  }, [defaultSize, storageKey])

  const handleProps = useMemo(
    () => ({
      onMouseDown,
      onDoubleClick,
      role: 'separator' as const,
      'aria-orientation': (direction === 'horizontal' ? 'vertical' : 'horizontal') as 'vertical' | 'horizontal',
      tabIndex: 0,
    }),
    [onMouseDown, onDoubleClick, direction],
  )

  return { size, handleProps }
}
