import { useNavigate } from 'react-router-dom'
import { Trash2 } from 'lucide-react'
import { Badge } from '../ui/Badge'
import { formatRelativeTime, formatStats, getFileIcon } from '../../lib/format'
import type { Document } from '../../types'

interface DocumentCardProps {
  document: Document
  onDelete?: (document: Document) => void
  deleting?: boolean
}

export function DocumentCard({ document, onDelete, deleting = false }: DocumentCardProps) {
  const navigate = useNavigate()
  const stats = formatStats(document.stats)
  const time = formatRelativeTime(document.created_at)
  const isRunning = document.status === 'running'

  return (
    <div className="group relative flex h-40 flex-col rounded-xl border border-border bg-elevated p-4 transition-colors hover:border-accent/50">
      <button
        type="button"
        aria-label={`删除 ${document.original_filename}`}
        disabled={deleting || isRunning}
        title={isRunning ? '索引进行中，暂不可删除' : '删除文档'}
        onClick={(event) => {
          event.stopPropagation()
          onDelete?.(document)
        }}
        className="absolute right-3 top-3 z-10 rounded-lg border border-transparent p-1.5 text-muted opacity-0 transition hover:border-error/30 hover:bg-error/10 hover:text-error group-hover:opacity-100 disabled:cursor-not-allowed disabled:opacity-40"
      >
        <Trash2 className="h-4 w-4" />
      </button>

      <button
        type="button"
        onClick={() => navigate(`/documents/${document.document_id}`)}
        className="flex h-full flex-col text-left"
      >
        <div className="mb-3 flex items-start justify-between gap-2 pr-8">
          <div className="flex min-w-0 items-center gap-2">
            <span className="text-xl">{getFileIcon(document.file_extension)}</span>
            <span className="truncate text-sm font-semibold text-primary" title={document.original_filename}>
              {document.original_filename}
            </span>
          </div>
          <Badge status={document.status} />
        </div>
        <p className="text-[13px] text-secondary">{stats}</p>
        <p className="mt-auto text-xs text-muted">{time}</p>
      </button>
    </div>
  )
}
