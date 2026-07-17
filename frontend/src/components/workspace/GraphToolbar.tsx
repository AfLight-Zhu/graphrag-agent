import { Maximize2, Minus, Plus, Search } from 'lucide-react'
import { LAYOUT_OPTIONS, type GraphLayoutMode } from '../../lib/graphConfig'

interface GraphToolbarProps {
  search: string
  onSearchChange: (value: string) => void
  layout: GraphLayoutMode
  onLayoutChange: (layout: GraphLayoutMode) => void
  onZoomIn: () => void
  onZoomOut: () => void
  onFit: () => void
  nodeCount: number
  edgeCount: number
}

export function GraphToolbar({
  search,
  onSearchChange,
  layout,
  onLayoutChange,
  onZoomIn,
  onZoomOut,
  onFit,
  nodeCount,
  edgeCount,
}: GraphToolbarProps) {
  return (
    <div className="pointer-events-none absolute inset-x-0 top-0 z-10 flex items-start justify-between gap-3 p-4">
      <div className="pointer-events-auto flex flex-col gap-3 animate-fade-in">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="搜索实体节点..."
            className="tech-input w-64 pl-9"
          />
        </div>
        <div className="glass-panel flex w-fit flex-wrap gap-2 rounded-xl px-3 py-2">
          <span className="stat-pill text-accent">
            <span className="h-1.5 w-1.5 animate-pulse-glow rounded-full bg-accent" />
            {nodeCount} 实体
          </span>
          <span className="stat-pill text-secondary">
            {edgeCount} 关系
          </span>
        </div>
      </div>

      <div className="pointer-events-auto flex items-center gap-2 animate-fade-in">
        <select
          value={layout}
          onChange={(e) => onLayoutChange(e.target.value as GraphLayoutMode)}
          className="tech-select"
        >
          {LAYOUT_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>{opt.label}</option>
          ))}
        </select>
        <div className="glass-panel flex overflow-hidden rounded-xl">
          <button type="button" onClick={onZoomIn} className="p-2 text-secondary transition hover:bg-white/5 hover:text-primary" title="放大">
            <Plus className="h-4 w-4" />
          </button>
          <button type="button" onClick={onZoomOut} className="border-x border-white/10 p-2 text-secondary transition hover:bg-white/5 hover:text-primary" title="缩小">
            <Minus className="h-4 w-4" />
          </button>
          <button type="button" onClick={onFit} className="p-2 text-secondary transition hover:bg-white/5 hover:text-primary" title="适应画布">
            <Maximize2 className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
