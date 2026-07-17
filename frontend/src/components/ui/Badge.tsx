import type { DocumentStatus } from '../../types'
import { STATUS_LABELS } from '../../lib/format'

const statusStyles: Record<string, string> = {
  pending: 'bg-white/10 text-muted',
  running: 'bg-accent/20 text-accent',
  indexed: 'bg-success/15 text-success',
  completed: 'bg-success/15 text-success',
  failed: 'bg-error/15 text-error',
}

interface BadgeProps {
  status: DocumentStatus | string
  label?: string
}

export function Badge({ status, label }: BadgeProps) {
  const style = statusStyles[status] ?? statusStyles.pending
  const text = label ?? STATUS_LABELS[status] ?? status
  return (
    <span className={`inline-flex items-center rounded-md px-2.5 py-0.5 text-xs font-medium ${style}`}>
      {text}
    </span>
  )
}
