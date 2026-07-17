import { useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { fetchJob, fetchJobResult } from '../api/indexJobs'
import { PageBackNav } from '../components/layout/PageBackNav'
import { Button } from '../components/ui/Button'
import { Panel } from '../components/ui/Panel'
import { UndevelopedBadge } from '../components/ui/UndevelopedBadge'

export function JobDetailPage() {
  const { jobId = '' } = useParams()
  const navigate = useNavigate()

  const { data: job, isLoading, isError } = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => fetchJob(jobId),
    enabled: !!jobId,
  })

  const { data: result } = useQuery({
    queryKey: ['job-result', jobId],
    queryFn: () => fetchJobResult(jobId),
    enabled: !!jobId && job?.status === 'completed',
  })

  if (isLoading) {
    return <div className="flex h-full items-center justify-center text-muted">加载任务详情...</div>
  }

  if (isError || !job) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4">
        <p className="text-secondary">索引任务不存在</p>
        <Button onClick={() => navigate('/documents')}>返回文档库</Button>
      </div>
    )
  }

  const stats = result?.stats ?? job.stats

  return (
    <div className="flex h-full min-h-0 flex-col overflow-hidden">
      <PageBackNav title="索引任务详情" />
      <div className="flex flex-col gap-6 overflow-auto p-8">
      <div className="flex items-center gap-3">
        <h1 className="text-xl font-semibold text-primary">索引任务详情</h1>
        <UndevelopedBadge label="审计视图 v1.1" />
      </div>

      <Panel className="max-w-3xl">
        <div className="flex flex-col gap-3 p-6 text-sm">
          <p><span className="text-secondary">job_id：</span>{job.job_id}</p>
          <p><span className="text-secondary">document_id：</span>{job.document_id}</p>
          <p><span className="text-secondary">状态：</span>{job.status}</p>
          {job.stage && <p><span className="text-secondary">阶段：</span>{job.stage}</p>}
          <p><span className="text-secondary">事件数：</span>{job.event_count}</p>
          {job.error && <p className="text-error">错误：{job.error}</p>}
        </div>
      </Panel>

      {stats && (
        <Panel title="统计信息" className="max-w-3xl">
          <div className="flex flex-col gap-2 p-6 text-sm text-primary">
            {stats.node_count != null && <p>节点数：{stats.node_count}</p>}
            {stats.block_count != null && <p>块数：{stats.block_count}</p>}
            {stats.edge_count != null && <p>边数：{stats.edge_count}</p>}
            {'total_elapsed_sec' in stats && stats.total_elapsed_sec != null && (
              <p>总耗时：{stats.total_elapsed_sec}s</p>
            )}
          </div>
        </Panel>
      )}

      {result?.extractions?.extractions && (
        <Panel title="抽取实体" className="max-w-3xl">
          <div className="max-h-64 overflow-auto p-6">
            {result.extractions.extractions.map((ext, i) => (
              <p key={i} className="mb-1 text-xs text-secondary">
                {ext.extraction_text} · {ext.extraction_class}
              </p>
            ))}
          </div>
        </Panel>
      )}

      <div className="flex gap-3">
        <Button onClick={() => navigate(`/documents/${job.document_id}`)}>进入工作台</Button>
        <Button variant="secondary" onClick={() => navigate('/documents')}>返回文档库</Button>
      </div>
      </div>
    </div>
  )
}
