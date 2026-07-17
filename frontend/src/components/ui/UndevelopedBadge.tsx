interface UndevelopedBadgeProps {
  label?: string
  className?: string
}

/** 标识当前后端版本尚未提供的功能 */
export function UndevelopedBadge({ label = '未开发', className = '' }: UndevelopedBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-md border border-warning/40 bg-warning/10 px-2 py-0.5 text-[10px] font-medium text-warning ${className}`}
      title="当前后端版本暂未提供此接口/功能"
    >
      {label}
    </span>
  )
}
