import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { deleteDocument, fetchDocuments } from '../api/documents'
import { ApiRequestError } from '../api/client'
import { DocumentCard } from '../components/documents/DocumentCard'
import { Button } from '../components/ui/Button'
import { DocumentGridSkeleton } from '../components/ui/LoadingSkeleton'
import { useToast } from '../context/ToastContext'
import type { Document } from '../types'

export function DocumentLibraryPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { showToast } = useToast()
  const [deletingId, setDeletingId] = useState<string | null>(null)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['documents'],
    queryFn: () => fetchDocuments(20, 0),
  })

  const deleteMutation = useMutation({
    mutationFn: (documentId: string) => deleteDocument(documentId),
    onSuccess: (_res, documentId) => {
      showToast('success', '文档已删除')
      queryClient.invalidateQueries({ queryKey: ['documents'] })
      queryClient.invalidateQueries({ queryKey: ['documents', 'sidebar'] })
      queryClient.removeQueries({ queryKey: ['document', documentId] })
    },
    onError: (err) => {
      const msg = err instanceof ApiRequestError ? err.message : '删除失败'
      showToast('error', msg)
    },
    onSettled: () => setDeletingId(null),
  })

  const handleDelete = useCallback((doc: Document) => {
    const confirmed = window.confirm(
      `确定删除「${doc.original_filename}」吗？\n\n将同时删除该文档的索引数据与知识图谱，此操作不可恢复。`,
    )
    if (!confirmed) return
    setDeletingId(doc.document_id)
    deleteMutation.mutate(doc.document_id)
  }, [deleteMutation])

  const docs = data?.items ?? []

  if (isLoading) {
    return (
      <div className="p-8">
        <DocumentGridSkeleton />
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4 p-8">
        <p className="text-secondary">无法加载文档列表，请检查后端服务</p>
        <Button onClick={() => navigate('/settings')}>查看系统设置</Button>
      </div>
    )
  }

  if (!docs.length) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-6 p-8">
        <span className="text-5xl">📭</span>
        <h1 className="text-xl font-semibold text-primary">暂无文档</h1>
        <p className="max-w-md text-center text-sm text-secondary">
          上传您的第一份文档，自动构建知识图谱并开始智能问答
        </p>
        <p className="text-xs text-muted">支持 PDF / Word / Excel / PPT / 图片 / HTML</p>
        <Button onClick={() => navigate('/upload')}>上传文档</Button>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-8 p-8">
      <section className="flex flex-col items-center gap-4 py-6 text-center">
        <h1 className="text-2xl font-semibold text-primary">多模态 RAG 文档智能工作台</h1>
        <p className="text-sm text-secondary">上传文档，自动构建知识图谱，开启可溯源智能问答</p>
        <Button onClick={() => navigate('/upload')}>上传文档</Button>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {docs.map((doc) => (
          <DocumentCard
            key={doc.document_id}
            document={doc}
            onDelete={handleDelete}
            deleting={deletingId === doc.document_id}
          />
        ))}
      </section>
    </div>
  )
}
