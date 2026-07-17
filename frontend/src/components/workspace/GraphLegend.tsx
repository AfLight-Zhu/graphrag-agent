import { getEntityColor, getEntityLabel } from '../../lib/graphConfig'

interface GraphLegendProps {
  labels: string[]
}

export function GraphLegend({ labels }: GraphLegendProps) {
  if (!labels.length) return null

  return (
    <div className="glass-panel pointer-events-auto absolute bottom-4 left-4 z-10 animate-fade-in rounded-xl px-4 py-3">
      <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-muted">图例</p>
      <div className="flex flex-col gap-1.5">
        {labels.map((label) => (
          <div key={label} className="flex items-center gap-2 text-xs">
            <span
              className="h-2.5 w-2.5 rounded-full shadow-glow-sm"
              style={{ backgroundColor: getEntityColor(label), boxShadow: `0 0 8px ${getEntityColor(label)}66` }}
            />
            <span className="text-secondary">{getEntityLabel(label)}</span>
            <span className="font-mono text-[10px] text-muted">{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
