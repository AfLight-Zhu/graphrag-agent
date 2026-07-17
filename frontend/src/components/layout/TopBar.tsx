import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Activity, ChevronLeft, Upload } from 'lucide-react'
import { Button } from '../ui/Button'
import { isHealthy, useHealth } from '../../hooks/useHealth'

const BACK_HOME_ROUTES = new Set(['/upload'])

export function TopBar() {
  const location = useLocation()
  const navigate = useNavigate()
  const { data: health, isError } = useHealth()
  const healthy = !isError && isHealthy(health)
  const showBackHome = BACK_HOME_ROUTES.has(location.pathname)

  return (
    <header className="relative flex h-12 shrink-0 items-center justify-between border-b border-white/5 bg-elevated/80 px-5 backdrop-blur-md">
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-accent/30 to-transparent" />

      <div className="flex min-w-0 items-center gap-3">
        {showBackHome && (
          <Link
            to="/documents"
            className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-secondary transition hover:border-accent/30 hover:text-accent"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            返回首页
          </Link>
        )}
        <Link
          to="/documents"
          className="flex min-w-0 items-center gap-2 text-xs text-muted transition hover:text-primary"
          title="返回文档库"
        >
          <Activity className="h-3.5 w-3.5 shrink-0 text-accent/80" />
          <span className="truncate">Multi-modal RAG Pipeline</span>
        </Link>
      </div>

      <div className="flex items-center gap-3">
        <Link to="/upload" className="hidden text-xs text-secondary transition hover:text-accent sm:block">
          快速上传
        </Link>
        <Button
          variant="primary"
          className="h-8 px-3 text-xs shadow-glow-sm"
          disabled={!healthy}
          onClick={() => navigate('/upload')}
        >
          <Upload className="mr-1.5 h-3.5 w-3.5" />
          上传文档
        </Button>
        <div className="glass-panel flex items-center gap-1.5 rounded-full px-2.5 py-1">
          <span className={`h-1.5 w-1.5 rounded-full ${healthy ? 'bg-success animate-pulse-glow' : 'bg-error'}`} />
          <span className="text-[11px] text-secondary">{healthy ? '服务正常' : '服务异常'}</span>
        </div>
      </div>
    </header>
  )
}
