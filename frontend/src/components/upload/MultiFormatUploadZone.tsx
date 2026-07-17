import { useCallback, useRef, useState } from 'react'
import { FolderOpen } from 'lucide-react'
import { ALLOWED_EXTENSIONS } from '../../lib/format'
import { formatFileSize, validateUploadFile } from '../../lib/upload'
import { useToast } from '../../context/ToastContext'

interface MultiFormatUploadZoneProps {
  file: File | null
  onFileSelect: (file: File | null) => void
  disabled?: boolean
}

export function MultiFormatUploadZone({ file, onFileSelect, disabled }: MultiFormatUploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragOver, setDragOver] = useState(false)
  const { showToast } = useToast()

  const handleFile = useCallback((f: File) => {
    const result = validateUploadFile(f)
    if (!result.valid) {
      showToast('error', result.message ?? '文件校验失败')
      return
    }
    onFileSelect(f)
    if (f.name.endsWith('.html') || f.name.endsWith('.htm')) {
      showToast('info', 'HTML 文件将使用 MinerU-HTML 模型解析')
    }
  }, [onFileSelect, showToast])

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    if (disabled) return
    const f = e.dataTransfer.files[0]
    if (f) handleFile(f)
  }, [disabled, handleFile])

  return (
    <div
      className={[
        'flex cursor-pointer flex-col items-center justify-center gap-3 rounded-[10px] border-2 border-dashed p-7 transition-colors',
        dragOver ? 'border-accent bg-accent/10' : 'border-border',
        file ? 'border-accent bg-accent/10' : 'hover:border-accent hover:bg-accent/10',
        disabled ? 'cursor-not-allowed opacity-50' : '',
      ].join(' ')}
      onClick={() => !disabled && inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
    >
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        accept={ALLOWED_EXTENSIONS.join(',')}
        disabled={disabled}
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) handleFile(f)
        }}
      />
      <FolderOpen className="h-8 w-8 text-accent" />
      <p className="text-sm text-primary">拖拽文件到此处，或点击选择</p>
      {file ? (
        <p className="text-[13px] text-accent">{file.name} · {formatFileSize(file.size)}</p>
      ) : (
        <p className="text-xs text-muted">最大 200MB</p>
      )}
    </div>
  )
}
