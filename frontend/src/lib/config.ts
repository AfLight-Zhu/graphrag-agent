const API_BASE_KEY = 'graphrag_api_base_url'
const DEFAULT_API_BASE = ''

export function getApiBaseUrl(): string {
  return localStorage.getItem(API_BASE_KEY) ?? DEFAULT_API_BASE
}

export function setApiBaseUrl(url: string): void {
  localStorage.setItem(API_BASE_KEY, url.replace(/\/$/, ''))
}

export function apiUrl(path: string): string {
  const base = getApiBaseUrl()
  return `${base}${path.startsWith('/') ? path : `/${path}`}`
}
