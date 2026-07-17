import type { ButtonHTMLAttributes } from 'react'

type Variant = 'primary' | 'secondary' | 'ghost'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  fullWidth?: boolean
}

const variants: Record<Variant, string> = {
  primary: 'bg-accent text-white hover:bg-accent-hover',
  secondary: 'bg-transparent border border-border text-primary hover:bg-white/5',
  ghost: 'bg-transparent text-secondary hover:bg-white/5',
}

export function Button({
  variant = 'primary',
  fullWidth,
  className = '',
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      className={[
        'inline-flex h-10 items-center justify-center rounded-lg px-4 text-sm font-medium transition-colors',
        variants[variant],
        fullWidth ? 'w-full' : '',
        disabled ? 'cursor-not-allowed opacity-50' : '',
        className,
      ].join(' ')}
      disabled={disabled}
      {...props}
    >
      {children}
    </button>
  )
}
