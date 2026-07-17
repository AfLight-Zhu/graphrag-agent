import { useToast } from '../../context/ToastContext'

const borderColors = {
  success: 'border-l-success',
  error: 'border-l-error',
  warning: 'border-l-warning',
  info: 'border-l-accent',
}

export function ToastContainer() {
  const { toasts, dismissToast } = useToast()

  if (!toasts.length) return null

  return (
    <div className="fixed right-4 top-16 z-50 flex w-80 flex-col gap-2">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`rounded-lg border border-border border-l-4 bg-elevated px-4 py-3 text-sm text-primary shadow-lg ${borderColors[t.type]}`}
          onClick={() => dismissToast(t.id)}
          role="alert"
        >
          {t.message}
        </div>
      ))}
    </div>
  )
}
