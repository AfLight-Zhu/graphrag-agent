import { useEffect, useState } from 'react'

import { useNavigate, useSearchParams } from 'react-router-dom'

import { useMutation, useQueryClient } from '@tanstack/react-query'

import { uploadDocument } from '../api/documents'

import { AdvancedOptionsPanel, type UploadOptions } from '../components/upload/AdvancedOptionsPanel'

import { EventLogPanel } from '../components/upload/EventLogPanel'

import { ExtractionStream } from '../components/upload/ExtractionStream'

import { IndexStepIndicator } from '../components/upload/IndexStepIndicator'

import { MultiFormatUploadZone } from '../components/upload/MultiFormatUploadZone'

import { PageBackNav } from '../components/layout/PageBackNav'
import { Button } from '../components/ui/Button'

import { Panel } from '../components/ui/Panel'

import { useToast } from '../context/ToastContext'

import { useIndexSSE } from '../hooks/useIndexSSE'

import { isHealthy, useHealth } from '../hooks/useHealth'

import { ApiRequestError } from '../api/client'



export function UploadPage() {

  const navigate = useNavigate()

  const [searchParams] = useSearchParams()

  const queryClient = useQueryClient()

  const { showToast } = useToast()

  const { data: health, isError: healthError } = useHealth()

  const healthy = !healthError && isHealthy(health)



  const [file, setFile] = useState<File | null>(null)

  const [jobId, setJobId] = useState<string | null>(searchParams.get('job'))

  const [uploadDocId, setUploadDocId] = useState<string | null>(searchParams.get('documentId'))

  const [options, setOptions] = useState<UploadOptions>({

    language: 'ch',

    is_ocr: false,

    enable_table: true,

    enable_formula: true,

  })



  useEffect(() => {

    const job = searchParams.get('job')

    const docId = searchParams.get('documentId')

    if (job) setJobId(job)

    if (docId) setUploadDocId(docId)

  }, [searchParams])



  const { steps, logs, extractions, completed, failed, documentId } = useIndexSSE({

    jobId,

    onComplete: () => {

      showToast('success', '索引完成')

      queryClient.invalidateQueries({ queryKey: ['documents'] })

      queryClient.invalidateQueries({ queryKey: ['document'] })

    },

    onError: (msg) => showToast('error', msg),

  })



  const resolvedDocId = documentId ?? uploadDocId



  const uploadMutation = useMutation({

    mutationFn: async () => {

      if (!file) throw new Error('请选择文件')

      const form = new FormData()

      form.append('file', file)

      form.append('language', options.language)

      form.append('is_ocr', String(options.is_ocr))

      form.append('enable_table', String(options.enable_table))

      form.append('enable_formula', String(options.enable_formula))

      form.append('auto_index', 'true')

      return uploadDocument(form)

    },

    onSuccess: (res) => {

      setJobId(res.job_id)

      setUploadDocId(res.document_id)

      showToast('success', res.message ?? '上传成功，索引已启动')

    },

    onError: (err) => {

      const msg = err instanceof ApiRequestError ? err.message : '上传失败'

      showToast('error', msg)

    },

  })



  const uploading = uploadMutation.isPending || (!!jobId && !completed && !failed)



  return (

    <div className="flex h-full min-h-0 flex-col overflow-hidden">

      <PageBackNav title="上传索引" />

      <div className="flex min-h-0 flex-1 gap-6 overflow-hidden p-6">

      <Panel className="w-[420px] shrink-0">

        <div className="flex flex-col gap-5 p-6">

          <h2 className="text-[15px] font-semibold text-primary">上传文档</h2>



          {!searchParams.get('job') && (

            <MultiFormatUploadZone

              file={file}

              onFileSelect={setFile}

              disabled={!healthy || uploading}

            />

          )}



          {searchParams.get('job') && (

            <p className="text-sm text-secondary">正在监视重新索引任务：{searchParams.get('job')}</p>

          )}



          <div>

            <p className="mb-1 text-[13px] font-semibold text-secondary">支持格式</p>

            <p className="text-xs text-muted">PDF · Word · Excel · PPT · 图片 · HTML</p>

          </div>



          {!searchParams.get('job') && (

            <AdvancedOptionsPanel options={options} onChange={setOptions} />

          )}



          {!healthy && (

            <p className="text-xs text-error">后端服务不可用，无法上传</p>

          )}



          {!jobId ? (

            <Button

              fullWidth

              disabled={!file || !healthy}

              onClick={() => uploadMutation.mutate()}

            >

              {uploadMutation.isPending ? '上传中...' : '开始上传'}

            </Button>

          ) : completed ? (

            <div className="flex flex-col gap-3">

              <p className="text-sm font-semibold text-success">✓ 索引已完成</p>

              <Button fullWidth onClick={() => navigate(`/documents/${resolvedDocId}`)}>

                进入工作台

              </Button>

            </div>

          ) : failed ? (

            <div className="flex flex-col gap-3">

              <p className="text-sm text-error">索引失败，请查看日志</p>

              <Button fullWidth onClick={() => { setJobId(null); setFile(null) }}>

                重新上传

              </Button>

            </div>

          ) : (

            <p className="text-center text-xs text-accent">索引进行中...</p>

          )}

        </div>

      </Panel>



      <div className="flex flex-1 flex-col gap-4">

        <Panel title="索引进度">

          <div className="p-5">

            <IndexStepIndicator steps={steps} />

          </div>

        </Panel>

        <EventLogPanel logs={logs} />

        <ExtractionStream extractions={extractions} />

      </div>

      </div>

    </div>

  )

}


