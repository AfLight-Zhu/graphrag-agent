import { ENTITY_COLORS } from '../../lib/format'
import type { Extraction } from '../../types'
import { Panel } from '../ui/Panel'

interface ExtractionStreamProps {
  extractions: Extraction[]
}

export function ExtractionStream({ extractions }: ExtractionStreamProps) {
  return (
    <Panel title="实体抽取流">
      <div className="flex flex-col gap-3 p-4">
        {extractions.length === 0 ? (
          <p className="text-xs text-muted">等待实体抽取...</p>
        ) : (
          extractions.map((ext, i) => {
            const color = ENTITY_COLORS[ext.extraction_class] ?? ENTITY_COLORS.component
            const role = ext.attributes?.role as string | undefined
            return (
              <div
                key={i}
                className="flex items-center gap-3 rounded-lg bg-white/[0.03] py-2 pl-0 pr-3 animate-in fade-in"
              >
                <div className="w-[3px] self-stretch rounded-sm" style={{ background: color }} />
                <div className="flex flex-col gap-0.5">
                  <span className="text-[10px] uppercase text-muted">{ext.extraction_class}</span>
                  <span className="text-sm font-semibold text-primary">{ext.extraction_text}</span>
                  {role && <span className="text-xs text-secondary">{role}</span>}
                </div>
              </div>
            )
          })
        )}
      </div>
    </Panel>
  )
}
