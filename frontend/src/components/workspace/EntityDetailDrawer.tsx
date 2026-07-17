import { MessageCircle, X } from 'lucide-react'
import { getEntityColor, getEntityLabel } from '../../lib/graphConfig'
import { Button } from '../ui/Button'
import type { KGNode } from '../../types'

interface EntityDetailDrawerProps {
  node: KGNode | null
  onClose: () => void
  onViewSource?: () => void
  onAskAbout?: (name: string) => void
}

export function EntityDetailDrawer({ node, onClose, onViewSource, onAskAbout }: EntityDetailDrawerProps) {
  if (!node) return null

  const color = getEntityColor(node.label)
  const hasBlock = !!node.provenance?.block

  return (
    <>
      <div className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className="fixed bottom-4 right-4 top-16 z-50 w-80 animate-slide-in glass-panel rounded-2xl p-5 shadow-panel">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <span
              className="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10px] font-medium"
              style={{ backgroundColor: `${color}22`, color }}
            >
              <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: color }} />
              {getEntityLabel(node.label)}
            </span>
            <h3 className="mt-2 text-lg font-semibold text-primary">{node.name}</h3>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1 text-muted transition hover:bg-white/5 hover:text-primary">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mb-4 h-px bg-gradient-to-r from-transparent via-accent/40 to-transparent" />

        <div className="mb-4 max-h-48 overflow-auto rounded-xl border border-white/5 bg-black/30 p-3">
          <p className="mb-1 text-[11px] font-semibold text-muted">属性 JSON</p>
          <pre className="font-mono text-[11px] leading-relaxed text-secondary">
            {JSON.stringify(node.properties, null, 2)}
          </pre>
        </div>

        <div className="flex flex-col gap-2">
          {hasBlock && (
            <Button variant="secondary" fullWidth onClick={onViewSource}>
              在原文中查看
            </Button>
          )}
          <Button variant="primary" fullWidth onClick={() => onAskAbout?.(node.name)}>
            <MessageCircle className="mr-1.5 h-4 w-4" />
            介绍一下 {node.name}
          </Button>
        </div>
      </div>
    </>
  )
}
