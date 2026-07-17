import { ALLOWED_EXTENSIONS, MAX_FILE_SIZE } from './format'

export interface UploadValidation {
  valid: boolean
  code?: 'UNSUPPORTED_FORMAT' | 'FILE_TOO_LARGE'
  message?: string
}

export function validateUploadFile(file: File): UploadValidation {
  const ext = '.' + (file.name.split('.').pop()?.toLowerCase() ?? '')
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return {
      valid: false,
      code: 'UNSUPPORTED_FORMAT',
      message: `不支持的文件格式：${ext}。支持：PDF / Word / Excel / PPT / 图片 / HTML`,
    }
  }
  if (file.size > MAX_FILE_SIZE) {
    return {
      valid: false,
      code: 'FILE_TOO_LARGE',
      message: '文件超过 200MB 大小限制',
    }
  }
  return { valid: true }
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
