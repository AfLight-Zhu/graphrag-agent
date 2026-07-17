import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../api/health'
import { UndevelopedBadge } from '../components/ui/UndevelopedBadge'
import { PageBackNav } from '../components/layout/PageBackNav'
import { Button } from '../components/ui/Button'
import { Panel } from '../components/ui/Panel'
import { getApiBaseUrl, setApiBaseUrl } from '../lib/config'
import { useToast } from '../context/ToastContext'

const CHECK_LABELS: Record<string, string> = {
  mineru_token: 'MinerU Token',
  deepseek_api: 'DeepSeek API',
  storage_writable: 'Storage',
  mineru_venv: 'MinerU 环境',
  langextract_venv: 'LangExtract 环境',
  bridge_pipeline: 'Bridge Pipeline',
}

export function SettingsPage() {
  const { showToast } = useToast()
  const [apiBase, setApiBase] = useState(getApiBaseUrl() || 'http://127.0.0.1:8780')

  const { data: health, refetch, isFetching } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    retry: false,
  })

  const handleSave = () => {
    setApiBaseUrl(apiBase)
    showToast('success', 'API 配置已保存')
    refetch()
  }

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden">
      <PageBackNav title="系统设置" />
      <div className="flex flex-col gap-6 overflow-auto p-8">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-semibold text-primary">系统设置</h1>
        <UndevelopedBadge label="API Key 配置未开发" />
      </div>

      <Panel className="max-w-2xl">
        <div className="flex flex-col gap-4 p-6">
          <h2 className="text-[15px] font-semibold text-primary">API 配置</h2>
          <label className="text-[13px] text-secondary">API Base URL</label>
          <input
            className="h-10 rounded-lg border border-border bg-white/5 px-3 text-sm text-primary focus:border-accent focus:outline-none"
            value={apiBase}
            onChange={(e) => setApiBase(e.target.value)}
            placeholder="http://127.0.0.1:8780"
          />
          <p className="text-xs text-muted">
            开发模式下留空使用 Vite 代理（/api → localhost:8780）
          </p>
          <Button className="w-32" onClick={handleSave}>保存配置</Button>
        </div>
      </Panel>

      <Panel className="max-w-2xl">
        <div className="flex flex-col gap-3 p-6">
          <h2 className="text-[15px] font-semibold text-primary">健康检查</h2>
          {health ? (
            Object.entries(health.checks).map(([key, ok]) => (
              <div key={key} className="flex items-center justify-between py-1">
                <span className="text-sm text-primary">{CHECK_LABELS[key] ?? key}</span>
                <span className={`flex items-center gap-1.5 text-xs ${ok ? 'text-success' : 'text-error'}`}>
                  <span className={`h-2 w-2 rounded-full ${ok ? 'bg-success' : 'bg-error'}`} />
                  {ok ? '正常' : '异常'}
                </span>
              </div>
            ))
          ) : (
            <p className="text-sm text-error">无法连接后端服务</p>
          )}
          <Button variant="secondary" className="mt-2 w-32" disabled={isFetching} onClick={() => refetch()}>
            {isFetching ? '刷新中...' : '刷新状态'}
          </Button>
        </div>
      </Panel>

      <p className="text-xs text-muted">
        前端 v1.0.0 · 后端 {health?.version ?? '—'}
      </p>
      </div>
    </div>
  )
}
