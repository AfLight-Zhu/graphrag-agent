import { Link } from 'react-router-dom'
import { ChevronLeft } from 'lucide-react'

interface PageBackNavProps {
  to?: string
  label?: string
  title?: string
  className?: string
}

export function PageBackNav({
  to = '/documents',
  label = '返回文档库',
  title,
  className = '',
}: PageBackNavProps) {
  return (
    <div className={`flex shrink-0 items-center gap-3 border-b border-white/5 bg-elevated/40 px-5 py-2.5 ${className}`}>
      <Link
        to={to}
        className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-secondary transition hover:bg-white/5 hover:text-accent"
      >
        <ChevronLeft className="h-4 w-4" />
        {label}
      </Link>
      {title ? (
        <>
          <span className="text-muted/40">/</span>
          <span className="text-xs font-medium text-primary">{title}</span>
        </>
      ) : null}
    </div>
  )
}
