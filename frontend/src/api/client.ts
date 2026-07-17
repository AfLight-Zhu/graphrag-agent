import { apiUrl } from '../lib/config'
import type { ApiError } from '../types'

export { apiUrl }

export class ApiRequestError extends Error {
  code: string
  status: number
  details?: Record<string, unknown>

  constructor(status: number, body: ApiError['error']) {
    super(body.message)
    this.name = 'ApiRequestError'
    this.code = body.code
    this.status = status
    this.details = body.details
  }
}

async function parseError(res: Response): Promise<ApiRequestError> {
  try {
    const body = (await res.json()) as ApiError
    return new ApiRequestError(res.status, body.error)
  } catch {
    return new ApiRequestError(res.status, {
      code: 'INTERNAL_ERROR',
      message: res.statusText || '请求失败',
    })
  }
}

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(apiUrl(path))
  if (!res.ok) throw await parseError(res)
  return res.json() as Promise<T>
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(apiUrl(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body != null ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw await parseError(res)
  return res.json() as Promise<T>
}

export async function apiPostForm<T>(path: string, formData: FormData): Promise<T> {
  const res = await fetch(apiUrl(path), { method: 'POST', body: formData })
  if (!res.ok) throw await parseError(res)
  return res.json() as Promise<T>
}

export async function apiDelete<T>(path: string): Promise<T> {
  const res = await fetch(apiUrl(path), { method: 'DELETE' })
  if (!res.ok) throw await parseError(res)
  return res.json() as Promise<T>
}

export function sseUrl(path: string): string {
  return apiUrl(path)
}
