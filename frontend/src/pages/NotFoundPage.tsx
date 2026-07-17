import { useNavigate } from 'react-router-dom'
import { PageBackNav } from '../components/layout/PageBackNav'
import { Button } from '../components/ui/Button'

export function NotFoundPage() {
  const navigate = useNavigate()

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden">
      <PageBackNav label="返回首页" />
      <div className="flex flex-1 flex-col items-center justify-center gap-5 p-8">
      <span className="text-6xl font-semibold text-muted">404</span>
      <h1 className="text-2xl font-semibold text-primary">页面未找到</h1>
      <p className="text-sm text-secondary">您访问的页面不存在，或文档已被删除。</p>
      <div className="flex gap-3">
        <Button onClick={() => navigate('/documents')}>返回文档库</Button>
        <Button variant="secondary" onClick={() => navigate('/upload')}>上传文档</Button>
      </div>
      </div>
    </div>
  )
}
