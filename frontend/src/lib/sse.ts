import type { IndexStep, StepState } from '../types'

export const INDEX_STEPS: { id: string; label: string; events: string[] }[] = [
  { id: 'mineru', label: 'MinerU 解析', events: ['mineru_started', 'mineru_done'] },
  { id: 'bridge', label: 'Bridge 适配', events: ['bridge_adapt_started', 'bridge_adapt_done'] },
  { id: 'langextract', label: 'LangExtract', events: ['langextract_started', 'langextract_done'] },
  { id: 'kg', label: 'KG 构建', events: ['kg_build_started', 'kg_done'] },
  { id: 'index', label: '查询索引', events: ['kg_index_ready'] },
]

const EVENT_TO_STEP: Record<string, number> = {}
INDEX_STEPS.forEach((step, i) => {
  step.events.forEach((ev) => { EVENT_TO_STEP[ev] = i })
})

export function createInitialSteps(): IndexStep[] {
  return INDEX_STEPS.map((s) => ({ id: s.id, label: s.label, state: 'pending' as StepState }))
}

export function applyIndexEvent(steps: IndexStep[], eventType: string): IndexStep[] {
  const next = steps.map((s) => ({ ...s }))

  if (eventType === 'error') {
    const activeIdx = next.findIndex((s) => s.state === 'active')
    if (activeIdx >= 0) next[activeIdx].state = 'error'
    return next
  }

  if (eventType === 'completed') {
    return next.map((s) => ({ ...s, state: 'done' as StepState }))
  }

  const stepIdx = EVENT_TO_STEP[eventType]
  if (stepIdx == null) return next

  const isStart = eventType.endsWith('_started') || eventType === 'kg_index_ready'
  const isDone = eventType.endsWith('_done') || eventType === 'kg_index_ready'

  if (isStart && !isDone) {
    for (let i = 0; i < stepIdx; i++) next[i].state = 'done'
    next[stepIdx].state = 'active'
  }
  if (isDone) {
    for (let i = 0; i <= stepIdx; i++) next[i].state = 'done'
    if (stepIdx + 1 < next.length && eventType !== 'kg_index_ready') {
      next[stepIdx + 1].state = 'active'
    }
  }

  return next
}

export function bboxToPixels(
  bbox: [number, number, number, number],
  containerWidth: number,
  containerHeight: number,
) {
  const [x0, y0, x1, y1] = bbox
  return {
    left: (x0 / 1000) * containerWidth,
    top: (y0 / 1000) * containerHeight,
    width: ((x1 - x0) / 1000) * containerWidth,
    height: ((y1 - y0) / 1000) * containerHeight,
  }
}
