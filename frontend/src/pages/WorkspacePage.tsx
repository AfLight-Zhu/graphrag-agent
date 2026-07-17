import { useCallback, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import {
  downloadFileUrl,
  fetchDocument,
  fetchExtractions,
  fetchKgEdges,
  fetchKgNodes,
  reindexDocument,
  submitQuery,
} from '../api/documents'
import { fetchJobResult } from '../api/indexJobs'
import { ChatPanel } from '../components/workspace/ChatPanel'
import { DocumentHeader } from '../components/workspace/DocumentHeader'
import { EntityDetailDrawer } from '../components/workspace/EntityDetailDrawer'
import { KnowledgeGraphView } from '../components/workspace/KnowledgeGraphView'
import { LeftPanel } from '../components/workspace/LeftPanel'
import { SourcePreviewView } from '../components/workspace/SourcePreviewView'
import { Button } from '../components/ui/Button'
import { ResizeDivider } from '../components/ui/ResizeDivider'
import { usePersistedPanelWidth } from '../hooks/usePersistedPanelWidth'
import { useToast } from '../context/ToastContext'
import { ApiRequestError } from '../api/client'
import type { ChatMessage, Citation, KGNode, WorkspaceTab } from '../types'

export function WorkspacePage() {
  const { documentId = '' } = useParams()
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const centerTab = (searchParams.get('tab') as WorkspaceTab) || 'graph'
  const setCenterTab = (tab: WorkspaceTab) => setSearchParams({ tab })

  const [leftTab, setLeftTab] = useState<'pipeline' | 'entity'>('entity')
  const [leftCollapsed, setLeftCollapsed] = useState(false)
  const [chatCollapsed, setChatCollapsed] = useState(false)
  const [selectedNode, setSelectedNode] = useState<KGNode | null>(null)
  const [highlightBlock, setHighlightBlock] = useState<Citation['block'] | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [querying, setQuerying] = useState(false)

  const chatPanelLimits = { min: 320, max: 820, defaultWidth: 480 }

  const {
    width: chatWidth,
    setClampedWidth: setChatWidth,
    persistWidth: persistChatWidth,
  } = usePersistedPanelWidth(
    'workspace_chat',
    chatPanelLimits.defaultWidth,
    chatPanelLimits.min,
    chatPanelLimits.max,
  )

  const handleChatResize = useCallback((deltaX: number) => {
    setChatWidth((prev) => prev - deltaX)
  }, [setChatWidth])

  const { data: document, isLoading: docLoading } = useQuery({
    queryKey: ['document', documentId],
    queryFn: () => fetchDocument(documentId),
    enabled: !!documentId,
  })

  const jobId = document?.latest_job_id

  const { data: jobResult } = useQuery({
    queryKey: ['job-result', jobId],
    queryFn: () => fetchJobResult(jobId!),
    enabled: !!jobId && document?.status === 'indexed',
  })

  const { data: nodes = [] } = useQuery({
    queryKey: ['kg-nodes', documentId],
    queryFn: () => fetchKgNodes(documentId),
    enabled: !!documentId && document?.status === 'indexed',
  })

  const { data: edges = [] } = useQuery({
    queryKey: ['kg-edges', documentId],
    queryFn: () => fetchKgEdges(documentId),
    enabled: !!documentId && document?.status === 'indexed',
  })

  const { data: extractionsData } = useQuery({
    queryKey: ['extractions', documentId],
    queryFn: () => fetchExtractions(documentId),
    enabled: !!documentId && document?.status === 'indexed',
  })

  const extractions = extractionsData?.extractions ?? jobResult?.extractions?.extractions ?? []
  const canChat = document?.status === 'indexed'

  const reindexMutation = useMutation({
    mutationFn: () => reindexDocument(documentId),
    onSuccess: (res) => {
      showToast('success', '重新索引已启动')
      navigate(`/upload?job=${res.job_id}&documentId=${documentId}`)
    },
    onError: (err) => {
      showToast('error', err instanceof ApiRequestError ? err.message : '重新索引失败')
    },
  })

  const handleSend = useCallback(async (question: string) => {
    if (!canChat || querying) return

    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: 'user', content: question }
    const loadingId = crypto.randomUUID()
    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: loadingId, role: 'assistant', content: '', loading: true },
    ])
    setQuerying(true)

    try {
      const res = await submitQuery(documentId, question)
      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingId
            ? {
                id: loadingId,
                role: 'assistant' as const,
                content: res.answer,
                citations: res.citations,
                retrieval_trace: res.retrieval_trace,
              }
            : m,
        ),
      )
    } catch (err) {
      const msg = err instanceof ApiRequestError ? err.message : '问答请求失败'
      setMessages((prev) =>
        prev.map((m) =>
          m.id === loadingId ? { id: loadingId, role: 'assistant' as const, content: '', error: msg } : m,
        ),
      )
      showToast('error', msg)
    } finally {
      setQuerying(false)
    }
  }, [canChat, querying, documentId, showToast])

  const handleCitationClick = useCallback((citation: Citation) => {
    if (citation.block) {
      setHighlightBlock(citation.block)
      setCenterTab('source')
    }
  }, [setCenterTab])

  const handleAskAbout = useCallback((name: string) => {
    handleSend(`介绍一下 ${name}`)
    setSelectedNode(null)
    setChatCollapsed(false)
  }, [handleSend])

  if (docLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="h-10 w-10 animate-pulse rounded-full border-2 border-accent/30 border-t-accent" />
      </div>
    )
  }

  if (!document) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4">
        <p className="text-secondary">文档不存在</p>
        <Button onClick={() => navigate('/documents')}>返回文档库</Button>
      </div>
    )
  }

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden">
      <DocumentHeader
        document={document}
        nodeCount={nodes.length}
        edgeCount={edges.length}
        centerTab={centerTab === 'source' ? 'source' : 'graph'}
        onTabChange={(tab) => setCenterTab(tab)}
        onReindex={() => reindexMutation.mutate()}
        onDownload={() => window.open(downloadFileUrl(documentId), '_blank')}
        reindexing={reindexMutation.isPending}
      />

      <div className="relative flex min-h-0 flex-1 overflow-hidden">
        {!leftCollapsed && (
          <div className="w-72 shrink-0 animate-fade-in">
            <LeftPanel
              leftTab={leftTab}
              onLeftTabChange={setLeftTab}
              extractions={extractions}
              documentStatus={document.status}
              jobStats={jobResult?.stats ?? document.stats}
              jobId={jobId}
              onViewJob={jobId ? () => navigate(`/jobs/${jobId}`) : undefined}
            />
          </div>
        )}

        <button
          type="button"
          onClick={() => setLeftCollapsed((v) => !v)}
          className="absolute left-0 top-1/2 z-20 -translate-y-1/2 rounded-r-lg border border-l-0 border-white/10 bg-elevated/90 p-1 text-muted transition hover:text-accent"
          style={{ left: leftCollapsed ? 0 : '288px' }}
        >
          {leftCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>

        <div className="relative flex min-h-0 flex-1 flex-col overflow-hidden">
          <div className="min-h-0 flex-1 overflow-hidden p-3">
            <div className="glass-panel h-full min-h-[480px] overflow-hidden rounded-2xl border-accent/10">
              {centerTab === 'graph' ? (
                <KnowledgeGraphView
                  nodes={nodes}
                  edges={edges}
                  selectedNodeId={selectedNode?.id}
                  onNodeClick={setSelectedNode}
                />
              ) : (
                <SourcePreviewView
                  documentId={documentId}
                  highlightBlock={highlightBlock}
                  enabled={document.status === 'indexed'}
                />
              )}
            </div>
          </div>
        </div>

        {!chatCollapsed ? (
          <>
            <ResizeDivider
              onResize={handleChatResize}
              onResizeEnd={persistChatWidth}
              className="bg-elevated/40"
            />
            <div
              className="flex min-h-0 shrink-0 animate-slide-in flex-col overflow-hidden border-l border-white/5 bg-elevated/90 p-3 backdrop-blur-md"
              style={{ width: chatWidth }}
            >
              <div className="mb-2 flex items-center justify-between">
                <p className="text-xs font-semibold text-secondary">智能问答</p>
                <button type="button" onClick={() => setChatCollapsed(true)} className="text-muted hover:text-primary">
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
              <ChatPanel
                className="min-h-0 flex-1"
                messages={messages}
                disabled={!canChat || querying}
                disabledHint={!canChat ? '请先完成索引' : undefined}
                onSend={handleSend}
                onCitationClick={handleCitationClick}
              />
            </div>
          </>
        ) : (
          <button
            type="button"
            onClick={() => setChatCollapsed(false)}
            className="flex w-10 shrink-0 flex-col items-center justify-center gap-2 border-l border-white/5 bg-elevated/80 text-muted transition hover:text-accent"
          >
            <ChevronLeft className="h-4 w-4" />
            <span className="text-[10px] [writing-mode:vertical-rl]">问答</span>
          </button>
        )}
      </div>

      <EntityDetailDrawer
        node={selectedNode}
        onClose={() => setSelectedNode(null)}
        onViewSource={() => {
          if (selectedNode?.provenance?.block) {
            setHighlightBlock(selectedNode.provenance.block)
            setCenterTab('source')
          }
          setSelectedNode(null)
        }}
        onAskAbout={handleAskAbout}
      />
    </div>
  )
}
