import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchBlocks, fetchMarkdown } from '../../api/documents'
import type { BlockRef, LayoutBlock } from '../../types'
import { UndevelopedBadge } from '../ui/UndevelopedBadge'
import { Button } from '../ui/Button'

interface SourcePreviewViewProps {
  documentId: string
  highlightBlock?: BlockRef | null
  enabled?: boolean
}

export function SourcePreviewView({ documentId, highlightBlock, enabled = true }: SourcePreviewViewProps) {
  const [mode, setMode] = useState<'blocks' | 'markdown'>('blocks')
  const [mdSource, setMdSource] = useState<'mineru' | 'normalized'>('mineru')

  const { data: blocksData, isLoading: blocksLoading, isError: blocksError } = useQuery({
    queryKey: ['blocks', documentId],
    queryFn: () => fetchBlocks(documentId),
    enabled: enabled && mode === 'blocks',
  })

  const { data: mdData, isLoading: mdLoading, isError: mdError } = useQuery({
    queryKey: ['markdown', documentId, mdSource],
    queryFn: () => fetchMarkdown(documentId, mdSource),
    enabled: enabled && mode === 'markdown',
  })

  const blocks = blocksData?.blocks ?? []

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2 border-b border-border px-4 py-2">
        <Button variant={mode === 'blocks' ? 'primary' : 'secondary'} className="h-8 text-xs" onClick={() => setMode('blocks')}>
          布局块
        </Button>
        <Button variant={mode === 'markdown' ? 'primary' : 'secondary'} className="h-8 text-xs" onClick={() => setMode('markdown')}>
          Markdown
        </Button>
        {mode === 'markdown' && (
          <select
            className="h-8 rounded border border-border bg-white/5 px-2 text-xs text-primary"
            value={mdSource}
            onChange={(e) => setMdSource(e.target.value as 'mineru' | 'normalized')}
          >
            <option value="mineru">MinerU 原文</option>
            <option value="normalized">Bridge 适配</option>
          </select>
        )}
        <UndevelopedBadge label="PDF 预览未开发" />
      </div>

      <div className="flex-1 overflow-auto">
        {mode === 'blocks' ? (
          <BlocksView blocks={blocks} highlightBlock={highlightBlock} loading={blocksLoading} error={blocksError} />
        ) : (
          <MarkdownView content={mdData?.content} loading={mdLoading} error={mdError} />
        )}
      </div>
    </div>
  )
}

function BlocksView({
  blocks,
  highlightBlock,
  loading,
  error,
}: {
  blocks: LayoutBlock[]
  highlightBlock?: BlockRef | null
  loading: boolean
  error: boolean
}) {
  if (loading) return <p className="p-6 text-sm text-muted">加载布局块...</p>
  if (error) return <p className="p-6 text-sm text-error">加载布局块失败</p>
  if (!blocks.length) return <p className="p-6 text-sm text-muted">暂无原文块数据</p>

  const pages = new Map<number, LayoutBlock[]>()
  for (const b of blocks) {
    const list = pages.get(b.page_idx) ?? []
    list.push(b)
    pages.set(b.page_idx, list)
  }

  const isHighlighted = (block: LayoutBlock) => {
    if (!highlightBlock?.bbox_norm || !block.bbox_norm) return false
    return (
      block.page_idx === highlightBlock.page_idx &&
      JSON.stringify(block.bbox_norm) === JSON.stringify(highlightBlock.bbox_norm)
    )
  }

  return (
    <div className="p-6">
      {[...pages.entries()].sort(([a], [b]) => a - b).map(([pageIdx, pageBlocks]) => (
        <div key={pageIdx} className="mb-6">
          <p className="mb-3 text-xs text-muted">第 {pageIdx + 1} 页</p>
          <div className="flex flex-col gap-2">
            {pageBlocks.map((block, i) => {
              const hl = isHighlighted(block)
              return (
                <div
                  key={i}
                  className={`rounded px-3 py-2 text-sm leading-relaxed ${
                    hl
                      ? 'border-2 border-[var(--color-citation-border)] bg-[var(--color-citation-bg)] text-accent'
                      : 'text-primary'
                  }`}
                >
                  {block.text}
                </div>
              )
            })}
          </div>
        </div>
      ))}
    </div>
  )
}

function MarkdownView({ content, loading, error }: { content?: string; loading: boolean; error: boolean }) {
  if (loading) return <p className="p-6 text-sm text-muted">加载 Markdown...</p>
  if (error) return <p className="p-6 text-sm text-error">加载 Markdown 失败</p>
  if (!content) return <p className="p-6 text-sm text-muted">暂无 Markdown 内容</p>
  return (
    <pre className="whitespace-pre-wrap p-6 font-mono text-xs leading-relaxed text-primary">{content}</pre>
  )
}
