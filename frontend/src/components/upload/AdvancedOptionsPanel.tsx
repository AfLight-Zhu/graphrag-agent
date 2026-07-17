import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'

export interface UploadOptions {
  language: string
  is_ocr: boolean
  enable_table: boolean
  enable_formula: boolean
}

interface AdvancedOptionsPanelProps {
  options: UploadOptions
  onChange: (options: UploadOptions) => void
}

export function AdvancedOptionsPanel({ options, onChange }: AdvancedOptionsPanelProps) {
  const [open, setOpen] = useState(false)

  return (
    <div className="flex flex-col gap-2">
      <button
        type="button"
        className="flex items-center gap-1 text-[13px] font-semibold text-secondary hover:text-primary"
        onClick={() => setOpen(!open)}
      >
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        高级选项
      </button>
      {open && (
        <div className="flex flex-col gap-2 pl-5 text-xs text-muted">
          <label className="flex items-center gap-2">
            语言：
            <select
              className="rounded border border-border bg-white/5 px-2 py-1 text-primary"
              value={options.language}
              onChange={(e) => onChange({ ...options, language: e.target.value })}
            >
              <option value="ch">中文</option>
              <option value="en">英文</option>
              <option value="auto">自动</option>
            </select>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={options.is_ocr}
              onChange={(e) => onChange({ ...options, is_ocr: e.target.checked })}
            />
            启用 OCR（扫描件建议开启）
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={options.enable_table}
              onChange={(e) => onChange({ ...options, enable_table: e.target.checked })}
            />
            表格识别
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={options.enable_formula}
              onChange={(e) => onChange({ ...options, enable_formula: e.target.checked })}
            />
            公式识别
          </label>
        </div>
      )}
    </div>
  )
}
