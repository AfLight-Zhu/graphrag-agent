import type { IndexStep } from '../../types'

interface IndexStepIndicatorProps {
  steps: IndexStep[]
}

const dotColors: Record<string, string> = {
  pending: 'bg-muted',
  active: 'bg-accent shadow-[0_0_6px_rgba(79,140,255,0.6)]',
  done: 'bg-success',
  error: 'bg-error',
}

export function IndexStepIndicator({ steps }: IndexStepIndicatorProps) {
  return (
    <div className="flex flex-wrap items-center gap-4">
      {steps.map((step, i) => (
        <div key={step.id} className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${dotColors[step.state]}`} />
          <span className={`text-[13px] ${
            step.state === 'pending' ? 'text-muted' : 'text-primary'
          }`}>
            {step.label}
          </span>
          {i < steps.length - 1 && <span className="mx-1 h-px w-4 bg-border" />}
        </div>
      ))}
    </div>
  )
}
