import { Link, useLocation, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  BookOpen,
  FileText,
  MessageSquare,
  Network,
  Settings,
  Sparkles,
} from 'lucide-react'
import { fetchDocuments } from '../../api/documents'
import { STATUS_LABELS } from '../../lib/format'

const NAV_ITEMS = [
  { path: '/documents', label: '工作台', icon: Sparkles, match: (p: string) => p === '/documents' || p.startsWith('/documents/') },
  { path: '/documents', label: '文档管理', icon: FileText, match: (p: string) => p.startsWith('/documents') },
  { path: '/upload', label: '上传索引', icon: BookOpen, match: (p: string) => p.startsWith('/upload') },
  { path: '/settings', label: '系统设置', icon: Settings, match: (p: string) => p.startsWith('/settings') },
]

export function Sidebar() {
  const location = useLocation()
  const { documentId } = useParams()
  const { data } = useQuery({
    queryKey: ['documents', 'sidebar'],
    queryFn: () => fetchDocuments(20, 0),
  })

  const docs = data?.items ?? []
  const onWorkspace = location.pathname.startsWith('/documents/') && !!documentId

  return (
    <aside className="relative flex w-[220px] shrink-0 flex-col border-r border-white/5 bg-elevated/95 backdrop-blur-md">
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-accent/5 to-transparent" />

      <div className="relative border-b border-white/5 px-4 py-5">
        <Link to="/documents" className="flex items-center gap-3">
          <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-accent to-indigo-500 shadow-glow-sm">
            <Network className="h-5 w-5 text-white" />
            <span className="absolute -right-0.5 -top-0.5 h-2 w-2 animate-pulse-glow rounded-full bg-success" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-wide text-primary">GraphRAG</p>
            <p className="text-[10px] text-muted">Knowledge Agent v1.0</p>
          </div>
        </Link>
      </div>

      <nav className="relative flex flex-col gap-1 px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const active = item.match(location.pathname)
          const Icon = item.icon
          return (
            <Link
              key={item.label}
              to={item.path}
              className={`nav-item ${active ? 'nav-item-active' : 'nav-item-inactive'}`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {item.label}
            </Link>
          )
        })}
        {onWorkspace && (
          <div className="nav-item nav-item-active mt-1">
            <MessageSquare className="h-4 w-4 shrink-0" />
            知识图谱
          </div>
        )}
      </nav>

      <div className="relative mx-3 mb-3 h-px bg-white/5" />

      <div className="relative flex flex-1 flex-col overflow-hidden px-3 pb-4">
        <p className="mb-2 px-1 text-[11px] font-semibold uppercase tracking-wider text-muted">最近文档</p>
        <div className="flex flex-1 flex-col gap-1 overflow-auto">
          {docs.slice(0, 12).map((doc) => {
            const active = doc.document_id === documentId
            return (
              <Link
                key={doc.document_id}
                to={`/documents/${doc.document_id}`}
                className={`rounded-lg px-2.5 py-2 transition-all ${
                  active
                    ? 'border border-accent/20 bg-accent/10 shadow-glow-sm'
                    : 'border border-transparent hover:bg-white/5'
                }`}
              >
                <p className="truncate text-[12px] text-primary">{doc.original_filename}</p>
                <p className={`text-[10px] ${
                  doc.status === 'indexed' ? 'text-success'
                  : doc.status === 'failed' ? 'text-error'
                  : doc.status === 'running' ? 'text-accent'
                  : 'text-muted'
                }`}>
                  {STATUS_LABELS[doc.status] ?? doc.status}
                </p>
              </Link>
            )
          })}
          {!docs.length && <p className="px-2 py-2 text-xs text-muted">暂无文档</p>}
        </div>
      </div>
    </aside>
  )
}
