export type GraphLayoutMode = 'force' | 'hierarchical' | 'circular'

export const LAYOUT_OPTIONS: { value: GraphLayoutMode; label: string }[] = [
  { value: 'force', label: '力导向布局' },
  { value: 'hierarchical', label: '层次布局' },
  { value: 'circular', label: '环形布局' },
]

export const ENTITY_LABELS: Record<string, string> = {
  component: '组件',
  concept: '概念',
  configuration: '配置',
  format: '格式',
  relationship: '关系',
  organization: '组织',
  entity: '实体',
  event: '事件',
  metric: '指标',
  time: '时间',
}

export const ENTITY_COLORS: Record<string, string> = {
  component: '#4f8cff',
  concept: '#9b59b6',
  configuration: '#f5a623',
  format: '#3ecf8e',
  relationship: '#ff6b6b',
  organization: '#2dd4bf',
  entity: '#38bdf8',
  event: '#fb923c',
  metric: '#f472b6',
  time: '#94a3b8',
}

export function getEntityColor(label: string): string {
  return ENTITY_COLORS[label] ?? ENTITY_COLORS.component
}

export const RELATION_LABELS: Record<string, string> = {
  related_to: '关联',
  researches: '研究',
  cooperates_with: '合作',
  co_publish: '联合发布',
  applied_in: '应用于',
  uses: '使用',
  based_on: '基于',
  includes: '包含',
  studies_at: '就读/进入',
  maintains: '维护',
  is_a: '是一种',
  dependency: '依赖',
  includes_dimension: '包含维度',
  solves: '解决',
  occurs_in: '发生于',
}

export function getRelationLabel(type: string): string {
  return RELATION_LABELS[type] ?? type
}

export function getEntityLabel(label: string): string {
  return ENTITY_LABELS[label] ?? label
}
