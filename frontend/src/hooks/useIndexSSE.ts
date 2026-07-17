import { useCallback, useEffect, useRef, useState } from 'react'
import { sseUrl } from '../api/client'
import { applyIndexEvent, createInitialSteps } from '../lib/sse'
import type { Extraction, IndexEvent, IndexStep } from '../types'

interface UseIndexSSEOptions {
  jobId: string | null
  onComplete?: (data: Record<string, unknown>) => void
  onError?: (message: string) => void
}

export function useIndexSSE({ jobId, onComplete, onError }: UseIndexSSEOptions) {
  const [steps, setSteps] = useState<IndexStep[]>(createInitialSteps)
  const [logs, setLogs] = useState<string[]>([])
  const [extractions, setExtractions] = useState<Extraction[]>([])
  const [completed, setCompleted] = useState(false)
  const [failed, setFailed] = useState(false)
  const [documentId, setDocumentId] = useState<string | null>(null)
  const esRef = useRef<EventSource | null>(null)
  const onCompleteRef = useRef(onComplete)
  const onErrorRef = useRef(onError)
  onCompleteRef.current = onComplete
  onErrorRef.current = onError

  const addLog = useCallback((line: string) => {
    setLogs((prev) => [...prev.slice(-199), line])
  }, [])

  const handleEvent = useCallback((event: IndexEvent) => {
    const { type, data } = event
    const ts = event.ts ? new Date(event.ts * 1000).toLocaleTimeString('zh-CN') : ''

    setSteps((prev) => applyIndexEvent(prev, type))

    if (type === 'uploaded') {
      addLog(`[${ts}] 文件已上传：${data.filename as string}`)
    } else if (type === 'mineru_log' || type === 'langextract_log') {
      addLog(`[${ts}] ${data.line as string}`)
    } else if (type === 'mineru_started') {
      addLog(`[${ts}] MinerU 解析开始...`)
    } else if (type === 'mineru_done') {
      addLog(`[${ts}] MinerU 解析完成`)
    } else if (type === 'bridge_adapt_started') {
      addLog(`[${ts}] Bridge 适配开始...`)
    } else if (type === 'bridge_adapt_done') {
      addLog(`[${ts}] Bridge 适配完成`)
    } else if (type === 'langextract_started') {
      addLog(`[${ts}] LangExtract 抽取实体中`)
    } else if (type === 'extraction') {
      const ext: Extraction = {
        extraction_class: data.extraction_class as string,
        extraction_text: data.extraction_text as string,
        attributes: data.attributes as Record<string, unknown>,
      }
      setExtractions((prev) => [...prev, ext])
      addLog(`[${ts}] 发现 ${ext.extraction_class}: ${ext.extraction_text}`)
    } else if (type === 'langextract_done') {
      addLog(`[${ts}] LangExtract 完成，共 ${data.extraction_count ?? '?'} 个实体`)
    } else if (type === 'kg_build_started') {
      addLog(`[${ts}] 知识图谱构建开始`)
    } else if (type === 'kg_done') {
      addLog(`[${ts}] KG 构建完成：${data.node_count} 节点`)
    } else if (type === 'kg_index_ready') {
      addLog(`[${ts}] 查询索引就绪`)
    } else if (type === 'completed') {
      setCompleted(true)
      if (data.document_id) setDocumentId(data.document_id as string)
      addLog(`[${ts}] 索引完成！`)
      onCompleteRef.current?.(data)
    } else if (type === 'error') {
      setFailed(true)
      const msg = (data.message as string) ?? '索引失败'
      addLog(`[${ts}] ERROR: ${msg}`)
      onErrorRef.current?.(msg)
    }
  }, [addLog])

  const reset = useCallback(() => {
    setSteps(createInitialSteps())
    setLogs([])
    setExtractions([])
    setCompleted(false)
    setFailed(false)
    setDocumentId(null)
  }, [])

  useEffect(() => {
    if (!jobId) return

    reset()
    const url = sseUrl(`/api/v1/index/jobs/${jobId}/events`)
    const es = new EventSource(url)
    esRef.current = es

    es.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data) as IndexEvent
        handleEvent(event)
        if (event.type === 'stream_end') es.close()
      } catch {
        // ignore parse errors
      }
    }

    es.onerror = () => {
      es.close()
    }

    return () => {
      es.close()
      esRef.current = null
    }
  }, [jobId, handleEvent, reset])

  return { steps, logs, extractions, completed, failed, documentId, reset }
}
