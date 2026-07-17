export const ALLOWED_EXTENSIONS = [
  '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
  '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp',
  '.html', '.htm',
]

export const MAX_FILE_SIZE = 209715200 // 200MB

export { ENTITY_COLORS, ENTITY_LABELS, getEntityColor, getEntityLabel } from './graphConfig'

export const STATUS_LABELS: Record<string, string> = {
  pending: '待处理',
  running: '索引中',
  indexed: '已索引',
  completed: '已完成',
  failed: '失败',
}

export function formatRelativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const sec = Math.floor(diff / 1000)
  if (sec < 60) return '刚刚'
  const min = Math.floor(sec / 60)
  if (min < 60) return `${min} 分钟前`
  const hr = Math.floor(min / 60)
  if (hr < 24) return `${hr} 小时前`
  const day = Math.floor(hr / 24)
  return `${day} 天前`
}

export function formatStats(stats?: { node_count?: number; block_count?: number; edge_count?: number }): string {
  if (!stats) return '—'
  const parts: string[] = []
  if (stats.node_count != null) parts.push(`${stats.node_count} 节点`)
  if (stats.block_count != null) parts.push(`${stats.block_count} 块`)
  if (stats.edge_count != null && stats.edge_count > 0) parts.push(`${stats.edge_count} 边`)
  return parts.length ? parts.join(' · ') : '—'
}

export function getFileIcon(ext?: string): string {
  const e = (ext ?? '').toLowerCase()
  if (e === '.pdf') return '📄'
  if (['.doc', '.docx'].includes(e)) return '📝'
  if (['.xls', '.xlsx'].includes(e)) return '📊'
  if (['.ppt', '.pptx'].includes(e)) return '📽️'
  if (['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'].includes(e)) return '🖼️'
  if (['.html', '.htm'].includes(e)) return '🌐'
  return '📁'
}
