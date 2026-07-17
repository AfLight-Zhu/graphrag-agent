import type { ReactNode } from 'react'

interface PanelProps {
  title?: string
  children: ReactNode
  className?: string
}

export function Panel({ title, children, className = '' }: PanelProps) {
  return (
    <div className={`flex flex-col overflow-hidden rounded-xl border border-border bg-elevated ${className}`}>
      {title && (
        <div className="border-b border-border px-5 py-3 text-[15px] font-semibold text-primary">
          {title}
        </div>
      )}
      <div className="flex-1 overflow-auto">{children}</div>
    </div>
  )
}
