export type DocumentStatus = 'pending' | 'running' | 'indexed' | 'failed'
export type JobStatus = 'pending' | 'running' | 'completed' | 'failed'

export interface DocumentStats {
  node_count?: number
  edge_count?: number
  block_count?: number
}

export interface Document {
  document_id: string
  original_filename: string
  file_extension?: string
  status: DocumentStatus
  created_at: string
  updated_at?: string
  stats?: DocumentStats
  latest_job_id?: string
}

export interface DocumentsListResponse {
  items: Document[]
  total: number
  limit: number
  offset: number
}

export interface UploadResponse {
  document_id: string
  job_id: string
  status: string
  message: string
  original_filename: string
  file_extension: string
  events_url: string
  status_url: string
}

export interface Extraction {
  extraction_class: string
  extraction_text: string
  char_interval?: { start_pos: number; end_pos: number } | null
  alignment_status?: string | null
  attributes?: Record<string, unknown>
}

export interface KGNode {
  id: string
  label: string
  name: string
  properties: Record<string, unknown>
  provenance: {
    document_id?: string
    char_interval?: { start_pos: number; end_pos: number }
    block?: BlockRef
  }
}

export interface KGEdge {
  source: string
  target: string
  type: string
  properties?: Record<string, unknown>
}

export interface BlockRef {
  page_idx: number
  bbox_norm?: [number, number, number, number]
  block_type?: string
}

export interface LayoutBlock {
  page_idx: number
  block_type?: string
  text: string
  bbox_norm?: [number, number, number, number]
  source_file?: string
}

export interface BlocksResponse {
  document_id: string
  blocks: LayoutBlock[]
}

export interface Citation {
  node_id?: string | null
  name: string
  document_id?: string | null
  source_stem?: string | null
  char_interval?: { start_pos: number; end_pos: number } | null
  retrieval_source: string
  block?: BlockRef | null
}

export interface RetrievalTrace {
  attempts?: number
  message_count?: number
  tools_called?: string[]
}

export interface RagResponse {
  schema_version?: string
  document_id: string
  job_id?: string
  question: string
  answer: string
  citations: Citation[]
  retrieval_trace?: RetrievalTrace
  elapsed_sec?: number
}

export interface IndexEvent {
  type: string
  data: Record<string, unknown>
  ts?: number
}

export interface HealthResponse {
  status: string
  version: string
  checks: Record<string, boolean>
}

export interface ApiError {
  error: {
    code: string
    message: string
    details?: Record<string, unknown>
    request_id?: string
  }
}

export type StepState = 'pending' | 'active' | 'done' | 'error'

export interface IndexStep {
  id: string
  label: string
  state: StepState
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations?: Citation[]
  retrieval_trace?: RetrievalTrace
  loading?: boolean
  error?: string
}

export type WorkspaceTab = 'graph' | 'source' | 'chat'

export interface IndexJobStatus {
  job_id: string
  document_id: string
  status: JobStatus
  stage?: string | null
  created_at: number
  updated_at?: number
  event_count: number
  error?: string | null
  stats?: DocumentStats & { total_elapsed_sec?: number }
}

export interface IndexJobResult {
  schema_version: string
  job_id: string
  document_id: string
  stage: string
  stats?: DocumentStats & {
    total_elapsed_sec?: number
    mineru_elapsed_sec?: number
    bridge_elapsed_sec?: number
    extraction_count?: number
  }
  nodes?: KGNode[]
  edges?: KGEdge[]
  extractions?: { extractions: Extraction[] }
}
