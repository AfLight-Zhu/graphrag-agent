import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { ChevronDown, ChevronRight, Send, Sparkles } from 'lucide-react'
import { Button } from '../ui/Button'
import type { ChatMessage, Citation } from '../../types'

interface ChatPanelProps {
  messages: ChatMessage[]
  disabled?: boolean
  disabledHint?: string
  onSend: (question: string) => void
  onCitationClick?: (citation: Citation, index: number) => void
  className?: string
}

export function ChatPanel({
  messages,
  disabled,
  disabledHint,
  onSend,
  onCitationClick,
  className = '',
}: ChatPanelProps) {
  const [input, setInput] = useState('')
  const [traceOpen, setTraceOpen] = useState(false)
  const lastAssistant = [...messages].reverse().find((m) => m.role === 'assistant' && m.retrieval_trace)

  const handleSend = () => {
    const q = input.trim()
    if (!q || disabled) return
    onSend(q)
    setInput('')
  }

  return (
    <div className={`flex h-full flex-col ${className}`}>
      <div className="mb-3 flex items-center gap-2">
        <Sparkles className="h-4 w-4 text-accent" />
        <h3 className="text-[15px] font-semibold text-primary">智能问答</h3>
        <span className="rounded-full bg-accent/10 px-2 py-0.5 text-[10px] text-accent">GraphRAG</span>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-3 overflow-auto">
        {messages.length === 0 && (
          <div className="rounded-xl border border-white/5 bg-black/20 p-3 text-xs leading-relaxed text-muted">
            输入问题，系统将基于知识图谱检索实体与文档块，返回答案与引用来源。
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`max-w-[95%] rounded-xl px-4 py-3 text-[13px] ${
              msg.role === 'user'
                ? 'ml-auto bg-accent/15 rounded-br-sm'
                : 'mr-auto bg-elevated rounded-bl-sm'
            }`}
          >
            {msg.loading ? (
              <span className="text-muted">思考中...</span>
            ) : msg.error ? (
              <span className="text-error">{msg.error}</span>
            ) : msg.role === 'assistant' ? (
              <div className="text-[13px] leading-relaxed text-primary">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            ) : (
              msg.content
            )}
            {msg.citations && msg.citations.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {msg.citations.map((cit, i) => (
                  <button
                    key={i}
                    type="button"
                    className="rounded bg-accent/20 px-2 py-0.5 text-xs text-accent hover:border hover:border-accent"
                    onClick={() => onCitationClick?.(cit, i)}
                    title={cit.name}
                  >
                    [{i + 1}] {cit.name}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {lastAssistant?.retrieval_trace && (
        <div className="mb-2">
          <button
            type="button"
            className="flex items-center gap-1 text-xs text-muted hover:text-secondary"
            onClick={() => setTraceOpen(!traceOpen)}
          >
            {traceOpen ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
            检索追踪
          </button>
          {traceOpen && (
            <pre className="mt-1 max-h-24 overflow-auto rounded bg-white/5 p-2 font-mono text-[11px] text-muted">
              {JSON.stringify(lastAssistant.retrieval_trace, null, 2)}
            </pre>
          )}
        </div>
      )}

      {disabledHint && disabled && (
        <p className="mb-2 text-xs text-warning">{disabledHint}</p>
      )}

      <div className="mt-auto flex gap-2 pt-2">
        <input
          className="tech-input h-10 flex-1"
          placeholder="例如：文档里有哪些机构？"
          value={input}
          disabled={disabled}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
        />
        <Button className="h-10 w-16 px-0" disabled={disabled || !input.trim()} onClick={handleSend}>
          <Send className="h-4 w-4" />
        </Button>
      </div>
    </div>
  )
}
