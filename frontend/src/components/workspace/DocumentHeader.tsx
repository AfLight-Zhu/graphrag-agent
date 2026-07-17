import { Download, RefreshCw } from 'lucide-react'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { getFileIcon } from '../../lib/format'
import type { Document } from '../../types'

interface DocumentHeaderProps {
  document: Document
  nodeCount?: number
  edgeCount?: number
  onReindex: () => void
  onDownload: () => void
  reindexing?: boolean
  centerTab?: 'graph' | 'source'
  onTabChange?: (tab: 'graph' | 'source') => void
}

export function DocumentHeader({
  document,
  nodeCount,
  edgeCount,
  onReindex,
  onDownload,
  reindexing,
  centerTab = 'graph',
  onTabChange,
}: DocumentHeaderProps) {
  const stats = document.stats

  return (
    <div className="relative flex shrink-0 items-center justify-between border-b border-white/5 bg-elevated/90 px-5 py-3 backdrop-blur-md">
      <div className="flex min-w-0 items-center gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-lg">{getFileIcon(document.file_extension)}</span>
            <h1 className="truncate text-base font-semibold text-primary">{document.original_filename}</h1>
            <Badge status={document.status} />
          </div>
          <p className="mt-0.5 text-[11px] text-muted">知识图谱 · GraphRAG Studio</p>
        </div>

        <div className="hidden items-center gap-2 md:flex">
          <span className="stat-pill text-accent">
            {nodeCount ?? stats?.node_count ?? 0} 实体
          </span>
          <span className="stat-pill text-secondary">
            {edgeCount ?? stats?.edge_count ?? 0} 关系
          </span>
          {stats?.block_count != null && (
            <span className="stat-pill text-muted">
              {stats.block_count} 文档块
            </span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-2">
        {onTabChange && (
          <div className="glass-panel mr-2 hidden rounded-xl p-1 sm:flex">
            <button
              type="button"
              onClick={() => onTabChange('graph')}
              className={`rounded-lg px-3 py-1.5 text-xs transition ${
                centerTab === 'graph' ? 'bg-accent/20 text-accent' : 'text-secondary hover:text-primary'
              }`}
            >
              知识图谱
            </button>
            <button
              type="button"
              onClick={() => onTabChange('source')}
              className={`rounded-lg px-3 py-1.5 text-xs transition ${
                centerTab === 'source' ? 'bg-accent/20 text-accent' : 'text-secondary hover:text-primary'
              }`}
            >
              原文预览
            </button>
          </div>
        )}
        <Button variant="secondary" className="h-8 px-3 text-xs" disabled={reindexing} onClick={onReindex}>
          <RefreshCw className={`mr-1.5 h-3.5 w-3.5 ${reindexing ? 'animate-spin' : ''}`} />
          {reindexing ? '索引中' : '重新索引'}
        </Button>
        <Button variant="secondary" className="h-8 px-3 text-xs" onClick={onDownload}>
          <Download className="mr-1.5 h-3.5 w-3.5" />
          下载
        </Button>
      </div>
    </div>
  )
}
