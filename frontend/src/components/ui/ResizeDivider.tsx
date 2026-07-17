import { useCallback, useRef, type MouseEvent as ReactMouseEvent } from 'react'

interface ResizeDividerProps {
  onResize: (deltaX: number) => void
  onResizeEnd?: () => void
  className?: string
}

export function ResizeDivider({ onResize, onResizeEnd, className = '' }: ResizeDividerProps) {
  const draggingRef = useRef(false)

  const handleMouseDown = useCallback((event: ReactMouseEvent<HTMLDivElement>) => {
    event.preventDefault()
    draggingRef.current = true
    document.body.style.cursor = 'col-resize'
    document.body.style.userSelect = 'none'

    const handleMouseMove = (moveEvent: MouseEvent) => {
      if (!draggingRef.current) return
      onResize(moveEvent.movementX)
    }

    const handleMouseUp = () => {
      draggingRef.current = false
      document.body.style.cursor = ''
      document.body.style.userSelect = ''
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('mouseup', handleMouseUp)
      onResizeEnd?.()
    }

    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('mouseup', handleMouseUp)
  }, [onResize, onResizeEnd])

  return (
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label="调整面板宽度"
      onMouseDown={handleMouseDown}
      className={`group relative z-20 w-2 shrink-0 cursor-col-resize touch-none ${className}`}
    >
      <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-white/10 transition group-hover:bg-accent/50 group-active:bg-accent" />
      <div className="absolute left-1/2 top-1/2 h-10 w-1 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white/15 opacity-0 transition group-hover:opacity-100 group-active:bg-accent group-active:opacity-100" />
    </div>
  )
}
