import { useCallback, useEffect, useState } from 'react'

const STORAGE_PREFIX = 'graphrag_panel_width_'

export function usePersistedPanelWidth(
  key: string,
  defaultWidth: number,
  minWidth: number,
  maxWidth: number,
) {
  const storageKey = `${STORAGE_PREFIX}${key}`

  const [width, setWidth] = useState(() => {
    if (typeof window === 'undefined') return defaultWidth
    const saved = Number(window.localStorage.getItem(storageKey))
    if (Number.isFinite(saved) && saved >= minWidth && saved <= maxWidth) {
      return saved
    }
    return defaultWidth
  })

  const clamp = useCallback(
    (value: number) => Math.min(maxWidth, Math.max(minWidth, value)),
    [maxWidth, minWidth],
  )

  const setClampedWidth = useCallback(
    (value: number | ((prev: number) => number)) => {
      setWidth((prev) => {
        const next = typeof value === 'function' ? value(prev) : value
        return clamp(next)
      })
    },
    [clamp],
  )

  const persistWidth = useCallback(() => {
    window.localStorage.setItem(storageKey, String(width))
  }, [storageKey, width])

  useEffect(() => {
    const handleResize = () => {
      setWidth((prev) => clamp(prev))
    }
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [clamp])

  return { width, setClampedWidth, persistWidth, clamp }
}
