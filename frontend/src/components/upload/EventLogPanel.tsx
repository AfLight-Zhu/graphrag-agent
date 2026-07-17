import { useEffect, useRef } from 'react'
import { Panel } from '../ui/Panel'

interface EventLogPanelProps {
  logs: string[]
}

export function EventLogPanel({ logs }: EventLogPanelProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  return (
    <Panel title="实时日志" className="h-[200px]">
      <div className="max-h-[160px] overflow-auto p-4 font-mono text-xs">
        {logs.length === 0 ? (
          <p className="text-muted">等待索引事件...</p>
        ) : (
          logs.map((line, i) => (
            <p
              key={i}
              className={`mb-1 ${
                line.includes('ERROR') ? 'text-error'
                : line.includes('LangExtract') ? 'text-accent'
                : 'text-muted'
              }`}
            >
              {line}
            </p>
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </Panel>
  )
}
