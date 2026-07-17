import { CheckCircle2, Circle, Workflow } from 'lucide-react'
import type { DocumentStats } from '../../types'
import { getEntityColor, getEntityLabel } from '../../lib/graphConfig'
import type { Extraction } from '../../types'

interface LeftPanelProps {
  leftTab: 'pipeline' | 'entity'
  onLeftTabChange: (tab: 'pipeline' | 'entity') => void
  extractions: Extraction[]
  documentStatus?: string
  jobStats?: DocumentStats & { total_elapsed_sec?: number; extraction_count?: number }
  jobId?: string | null
  onViewJob?: () => void
}

const PIPELINE_STEPS = [
  'MinerU 解析',
  'Bridge 适配',
  'LangExtract',
  'KG 构建',
  '查询索引',
]

export function LeftPanel({
  leftTab,
  onLeftTabChange,
  extractions,
  documentStatus,
  jobStats,
  jobId,
  onViewJob,
}: LeftPanelProps) {
  const indexed = documentStatus === 'indexed'

  return (
    <div className="flex h-full flex-col border-r border-white/5 bg-elevated/60 p-4 backdrop-blur-sm">
      <div className="mb-4 flex items-center gap-2">
        <Workflow className="h-4 w-4 text-accent" />
        <p className="text-sm font-semibold text-primary">分析面板</p>
      </div>

      <div className="mb-4 flex gap-1 rounded-xl bg-black/20 p-1">
        {(['pipeline', 'entity'] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => onLeftTabChange(tab)}
            className={`flex-1 rounded-lg py-2 text-xs transition ${
              leftTab === tab ? 'bg-accent/20 text-accent' : 'text-secondary hover:text-primary'
            }`}
          >
            {tab === 'pipeline' ? '索引流程' : '实体列表'}
          </button>
        ))}
      </div>

      {leftTab === 'pipeline' ? (
        <div className="flex flex-col gap-2 animate-fade-in">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-muted">Pipeline 状态</p>
            {jobId && onViewJob && (
              <button type="button" className="text-[11px] text-accent hover:underline" onClick={onViewJob}>
                详情
              </button>
            )}
          </div>
          {PIPELINE_STEPS.map((step, i) => (
            <div key={step} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-xs">
              {indexed ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-success" />
              ) : (
                <Circle className="h-3.5 w-3.5 text-muted" />
              )}
              <span className={indexed ? 'text-secondary' : 'text-muted'}>{step}</span>
              {indexed && i === PIPELINE_STEPS.length - 1 && (
                <span className="ml-auto font-mono text-[10px] text-success">DONE</span>
              )}
            </div>
          ))}
          {indexed && jobStats && (
            <div className="glass-panel mt-2 grid grid-cols-2 gap-2 rounded-xl p-3 text-xs">
              {jobStats.node_count != null && (
                <div><span className="text-muted">节点</span><p className="font-mono text-accent">{jobStats.node_count}</p></div>
              )}
              {jobStats.edge_count != null && (
                <div><span className="text-muted">边</span><p className="font-mono text-primary">{jobStats.edge_count}</p></div>
              )}
              {jobStats.block_count != null && (
                <div><span className="text-muted">块</span><p className="font-mono text-primary">{jobStats.block_count}</p></div>
              )}
              {jobStats.total_elapsed_sec != null && (
                <div><span className="text-muted">耗时</span><p className="font-mono text-primary">{jobStats.total_elapsed_sec}s</p></div>
              )}
            </div>
          )}
        </div>
      ) : (
        <div className="flex flex-1 flex-col gap-1.5 overflow-auto animate-fade-in">
          <p className="text-xs text-muted">{extractions.length} 个抽取实体</p>
          {extractions.map((ext, i) => (
            <div
              key={i}
              className="rounded-lg border border-white/5 bg-black/20 px-2.5 py-2 text-xs transition hover:border-accent/20"
            >
              <div className="flex items-center gap-2">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: getEntityColor(ext.extraction_class), boxShadow: `0 0 6px ${getEntityColor(ext.extraction_class)}66` }}
                />
                <span className="font-medium text-primary">{ext.extraction_text}</span>
              </div>
              <p className="mt-1 pl-4 text-[10px] text-muted">{getEntityLabel(ext.extraction_class)}</p>
            </div>
          ))}
          {!extractions.length && <p className="text-xs text-muted">暂无实体，完成索引后展示</p>}
        </div>
      )}
    </div>
  )
}
