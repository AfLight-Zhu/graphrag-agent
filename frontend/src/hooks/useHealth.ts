import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../api/health'

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 30000,
    retry: 1,
  })
}

export function isHealthy(data?: { status: string; checks?: Record<string, boolean> }): boolean {
  if (!data) return false
  const checks = data.checks ?? {}
  const coreOk =
    checks.mineru_token !== false &&
    checks.deepseek_api !== false &&
    checks.storage_writable !== false
  return coreOk && (data.status === 'ok' || data.status === 'degraded')
}
