import { apiGet } from './client'
import type { IndexJobResult, IndexJobStatus } from '../types'

export function fetchJob(jobId: string) {
  return apiGet<IndexJobStatus>(`/api/v1/index/jobs/${jobId}`)
}

export function fetchJobResult(jobId: string) {
  return apiGet<IndexJobResult>(`/api/v1/index/jobs/${jobId}/result`)
}
