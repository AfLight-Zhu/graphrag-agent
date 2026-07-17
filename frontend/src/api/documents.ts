import { apiGet, apiPost, apiPostForm, apiUrl } from './client'
import type {
  BlocksResponse,
  Document,
  DocumentsListResponse,
  Extraction,
  KGEdge,
  KGNode,
  RagResponse,
  UploadResponse,
} from '../types'

export function fetchDocuments(limit = 20, offset = 0) {
  return apiGet<DocumentsListResponse>(`/api/v1/documents?limit=${limit}&offset=${offset}`)
}

export function fetchDocument(documentId: string) {
  return apiGet<Document>(`/api/v1/documents/${documentId}`)
}

export function uploadDocument(formData: FormData) {
  return apiPostForm<UploadResponse>('/api/v1/documents', formData)
}

export function reindexDocument(documentId: string) {
  return apiPost<UploadResponse>(`/api/v1/documents/${documentId}/index`, { force: true })
}

export function deleteDocument(documentId: string) {
  return apiPost<{ document_id: string; deleted: boolean; job_id?: string | null; job_deleted?: boolean }>(
    `/api/v1/documents/${documentId}/delete`,
  )
}

export function fetchKgNodes(documentId: string) {
  return apiGet<KGNode[]>(`/api/v1/documents/${documentId}/kg/nodes`)
}

export function fetchKgEdges(documentId: string) {
  return apiGet<KGEdge[]>(`/api/v1/documents/${documentId}/kg/edges`)
}

export function fetchExtractions(documentId: string) {
  return apiGet<{ extractions: Extraction[] }>(`/api/v1/documents/${documentId}/extractions`)
}

export function fetchBlocks(documentId: string, pageIdx?: number) {
  const q = pageIdx != null ? `?page_idx=${pageIdx}` : ''
  return apiGet<BlocksResponse>(`/api/v1/documents/${documentId}/blocks${q}`)
}

export function fetchMarkdown(documentId: string, source: 'mineru' | 'normalized' = 'mineru') {
  return apiGet<{ document_id: string; source: string; content: string }>(
    `/api/v1/documents/${documentId}/content/markdown?source=${source}`,
  )
}

export function downloadFileUrl(documentId: string) {
  return apiUrl(`/api/v1/documents/${documentId}/file`)
}

export function submitQuery(documentId: string, question: string) {
  return apiPost<RagResponse>('/api/v1/query', {
    document_id: documentId,
    question,
    options: { stream: false, include_trace: true },
  })
}
