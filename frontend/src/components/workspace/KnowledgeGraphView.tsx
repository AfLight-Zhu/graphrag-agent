import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { DataSet, Network } from 'vis-network/standalone'
import { getEntityColor, getRelationLabel } from '../../lib/graphConfig'
import type { GraphLayoutMode } from '../../lib/graphConfig'
import type { KGEdge, KGNode } from '../../types'
import { GraphLegend } from './GraphLegend'
import { GraphToolbar } from './GraphToolbar'

interface KnowledgeGraphViewProps {
  nodes: KGNode[]
  edges: KGEdge[]
  selectedNodeId?: string | null
  onNodeClick?: (node: KGNode) => void
}

type VisNode = Record<string, unknown>
type VisEdge = Record<string, unknown>

function resolveLayoutMode(edges: KGEdge[], preferred: GraphLayoutMode): GraphLayoutMode {
  if (edges.length === 0 && preferred === 'force') return 'circular'
  return preferred
}

function seedPosition(index: number, total: number) {
  const angle = (2 * Math.PI * index) / Math.max(total, 1)
  const radius = Math.min(280, 80 + total * 6)
  return {
    x: radius * Math.cos(angle),
    y: radius * Math.sin(angle),
  }
}

function buildVisNodeStyle(
  n: KGNode,
  selectedNodeId: string | null | undefined,
  search: string,
): VisNode {
  const color = getEntityColor(n.label)
  const query = search.trim().toLowerCase()
  const matched = !query || n.name.toLowerCase().includes(query) || n.label.toLowerCase().includes(query)
  const selected = selectedNodeId === n.id
  const dimmed = Boolean(query && !matched)

  return {
    id: n.id,
    label: n.name,
    color: {
      background: dimmed ? '#1a2540' : color,
      border: selected ? '#ffffff' : color,
      highlight: { background: color, border: '#ffffff' },
      hover: { background: color, border: '#ffffff' },
    },
    font: {
      color: dimmed ? '#5c6b85' : '#e8edf7',
      size: selected ? 13 : 11,
      face: 'Inter, PingFang SC, sans-serif',
    },
    borderWidth: selected ? 2.5 : 1.5,
    size: selected ? 22 : 16,
    opacity: dimmed ? 0.3 : 1,
  }
}

function buildVisNode(
  n: KGNode,
  index: number,
  total: number,
  selectedNodeId: string | null | undefined,
  search: string,
): VisNode {
  const color = getEntityColor(n.label)
  const query = search.trim().toLowerCase()
  const matched = !query || n.name.toLowerCase().includes(query) || n.label.toLowerCase().includes(query)
  const selected = selectedNodeId === n.id
  const dimmed = Boolean(query && !matched)
  const seed = seedPosition(index, total)

  return {
    id: n.id,
    label: n.name,
    x: seed.x,
    y: seed.y,
    color: {
      background: dimmed ? '#1a2540' : color,
      border: selected ? '#ffffff' : color,
      highlight: { background: color, border: '#ffffff' },
      hover: { background: color, border: '#ffffff' },
    },
    font: {
      color: dimmed ? '#5c6b85' : '#e8edf7',
      size: selected ? 13 : 11,
      face: 'Inter, PingFang SC, sans-serif',
    },
    borderWidth: selected ? 2.5 : 1.5,
    shape: 'dot',
    size: selected ? 22 : 16,
    opacity: dimmed ? 0.3 : 1,
  }
}

function buildVisEdge(
  e: KGEdge,
  index: number,
  nodes: KGNode[],
  nodeIdSet: Set<string>,
  nameToId: Map<string, string>,
  search: string,
): VisEdge | null {
  const from = nodeIdSet.has(e.source) ? e.source : nameToId.get(e.source)
  const to = nodeIdSet.has(e.target) ? e.target : nameToId.get(e.target)
  if (!from || !to) return null

  const query = search.trim().toLowerCase()
  const fromNode = nodes.find((n) => n.id === from)
  const toNode = nodes.find((n) => n.id === to)
  const dimmed = Boolean(query && (
    !(fromNode?.name.toLowerCase().includes(query) || fromNode?.label.toLowerCase().includes(query))
    && !(toNode?.name.toLowerCase().includes(query) || toNode?.label.toLowerCase().includes(query))
  ))

  return {
    id: `e${index}`,
    from,
    to,
    label: dimmed ? '' : getRelationLabel(e.type),
    title: e.type,
    arrows: { to: { enabled: true, scaleFactor: 0.65 } },
    color: {
      color: dimmed ? '#243049' : '#6d8fbf',
      highlight: '#4f8cff',
      hover: '#6ba0ff',
      opacity: dimmed ? 0.12 : 0.75,
    },
    width: dimmed ? 0.8 : 1,
    font: {
      color: '#b8c9de',
      size: 8,
      strokeWidth: 0,
      background: 'rgba(7, 11, 20, 0.65)',
      align: 'middle',
    },
    smooth: false,
  }
}

function buildVisualUpdates(
  nodes: KGNode[],
  edges: KGEdge[],
  selectedNodeId: string | null | undefined,
  search: string,
) {
  const nodeIdSet = new Set(nodes.map((n) => n.id))
  const nameToId = new Map(nodes.map((n) => [n.name, n.id]))
  const visNodes = nodes.map((n) => buildVisNodeStyle(n, selectedNodeId, search))
  const visEdges = edges.flatMap((e, i) => {
    const edge = buildVisEdge(e, i, nodes, nodeIdSet, nameToId, search)
    return edge ? [edge] : []
  })
  return { visNodes, visEdges }
}

function buildGraphData(
  nodes: KGNode[],
  edges: KGEdge[],
  selectedNodeId: string | null | undefined,
  search: string,
) {
  const nodeIdSet = new Set(nodes.map((n) => n.id))
  const nameToId = new Map(nodes.map((n) => [n.name, n.id]))
  const visNodes = nodes.map((n, i) =>
    buildVisNode(n, i, nodes.length, selectedNodeId, search),
  )
  const visEdges = edges.flatMap((e, i) => {
    const edge = buildVisEdge(e, i, nodes, nodeIdSet, nameToId, search)
    return edge ? [edge] : []
  })
  return { visNodes, visEdges }
}

function getNetworkOptions(layout: GraphLayoutMode, edgeCount: number) {
  const effective = edgeCount === 0 && layout === 'force' ? 'circular' : layout

  const interaction = {
    dragNodes: true,
    dragView: true,
    zoomView: true,
    hideEdgesOnDrag: true,
    hideEdgesOnZoom: true,
    hover: false,
    multiselect: false,
    navigationButtons: false,
    keyboard: { enabled: false },
    zoomSpeed: 1,
    wheel: { enabled: true, speed: 1, modifierKey: undefined as undefined },
  }

  const edgesDefaults = {
    smooth: false,
    font: { size: 8, strokeWidth: 0 },
    scaling: {
      label: {
        enabled: true,
        min: 7,
        max: 9,
        maxVisible: 24,
        drawThreshold: 4,
      },
    },
  }

  if (effective === 'hierarchical') {
    return {
      edges: edgesDefaults,
      layout: {
        hierarchical: {
          direction: 'UD',
          sortMethod: 'directed',
          levelSeparation: 110,
          nodeSpacing: 120,
        },
      },
      physics: { enabled: false },
      interaction,
    }
  }

  if (effective === 'circular') {
    return {
      edges: edgesDefaults,
      physics: { enabled: false },
      interaction,
    }
  }

  return {
    edges: edgesDefaults,
    physics: {
      enabled: true,
      stabilization: { iterations: 80, fit: true, updateInterval: 25 },
      barnesHut: {
        gravitationalConstant: -2200,
        centralGravity: 0.12,
        springLength: 140,
        springConstant: 0.04,
        damping: 0.35,
        avoidOverlap: 0.15,
      },
    },
    interaction,
  }
}

export function KnowledgeGraphView({ nodes, edges, selectedNodeId, onNodeClick }: KnowledgeGraphViewProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const networkRef = useRef<Network | null>(null)
  const nodesDsRef = useRef<DataSet<VisNode> | null>(null)
  const edgesDsRef = useRef<DataSet<VisEdge> | null>(null)
  const fitTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const stabilizingRef = useRef(false)
  const containerSizeRef = useRef({ width: 0, height: 0 })

  const [search, setSearch] = useState('')
  const [layout, setLayout] = useState<GraphLayoutMode>('force')
  const [networkReady, setNetworkReady] = useState(false)

  const nodesRef = useRef(nodes)
  const edgesRef = useRef(edges)
  const searchRef = useRef(search)
  const selectedRef = useRef(selectedNodeId)
  const layoutRef = useRef<GraphLayoutMode>('force')
  const onNodeClickRef = useRef(onNodeClick)

  onNodeClickRef.current = onNodeClick
  nodesRef.current = nodes
  edgesRef.current = edges
  searchRef.current = search
  selectedRef.current = selectedNodeId
  layoutRef.current = resolveLayoutMode(edges, layout)

  const effectiveLayout = layoutRef.current

  const uniqueLabels = useMemo(
    () => [...new Set(nodes.map((n) => n.label))].sort(),
    [nodes],
  )

  const structureKey = useMemo(
    () => `${nodes.map((n) => n.id).join('|')}::${edges.map((e) => `${e.source}-${e.target}-${e.type}`).join('|')}::${effectiveLayout}`,
    [nodes, edges, effectiveLayout],
  )

  const clearFitTimer = useCallback(() => {
    if (fitTimerRef.current) {
      clearTimeout(fitTimerRef.current)
      fitTimerRef.current = null
    }
  }, [])

  const fitNetwork = useCallback((animate = false) => {
    const network = networkRef.current
    const container = containerRef.current
    if (!network || !container) return

    const { width, height } = container.getBoundingClientRect()
    if (width < 8 || height < 8) return

    network.redraw()
    network.fit({
      animation: animate ? { duration: 200, easingFunction: 'easeInOutQuad' } : false,
    })
  }, [])

  const scheduleFit = useCallback((animate = false, delayMs = 0) => {
    clearFitTimer()
    fitTimerRef.current = setTimeout(() => fitNetwork(animate), delayMs)
  }, [clearFitTimer, fitNetwork])

  const captureNodePositions = useCallback(() => {
    const network = networkRef.current
    const nodesDs = nodesDsRef.current
    if (!network || !nodesDs) return

    const positions = network.getPositions()
    const updates = Object.entries(positions).map(([id, pos]) => ({
      id,
      x: pos.x,
      y: pos.y,
    }))
    if (updates.length) {
      nodesDs.update(updates)
    }
  }, [])

  const applyGraphData = useCallback((animateFit = false) => {
    const network = networkRef.current
    const nodesDs = nodesDsRef.current
    const edgesDs = edgesDsRef.current
    const graphNodes = nodesRef.current
    const graphEdges = edgesRef.current
    if (!network || !nodesDs || !edgesDs || !graphNodes.length) return

    const currentLayout = layoutRef.current
    const { visNodes, visEdges } = buildGraphData(
      graphNodes,
      graphEdges,
      selectedRef.current,
      searchRef.current,
    )

    nodesDs.clear()
    edgesDs.clear()
    nodesDs.add(visNodes)
    edgesDs.add(visEdges)

    network.setOptions(getNetworkOptions(currentLayout, graphEdges.length))

    if (currentLayout === 'force' && graphEdges.length > 0) {
      stabilizingRef.current = true
      network.setOptions({ physics: { enabled: true } })
      network.stabilize(80)
      scheduleFit(false, 350)
    } else {
      stabilizingRef.current = false
      network.setOptions({ physics: { enabled: false } })
      captureNodePositions()
      scheduleFit(animateFit, 0)
    }
  }, [captureNodePositions, scheduleFit])

  const applyVisualState = useCallback(() => {
    const nodesDs = nodesDsRef.current
    const edgesDs = edgesDsRef.current
    if (!nodesDs || !edgesDs || !nodesRef.current.length) return

    const { visNodes, visEdges } = buildVisualUpdates(
      nodesRef.current,
      edgesRef.current,
      selectedRef.current,
      searchRef.current,
    )
    nodesDs.update(visNodes)
    edgesDs.update(visEdges)
  }, [])

  const applyGraphDataRef = useRef(applyGraphData)
  const fitNetworkRef = useRef(fitNetwork)
  const captureNodePositionsRef = useRef(captureNodePositions)
  applyGraphDataRef.current = applyGraphData
  fitNetworkRef.current = fitNetwork
  captureNodePositionsRef.current = captureNodePositions

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const nodesDs = new DataSet<VisNode>([])
    const edgesDs = new DataSet<VisEdge>([])
    nodesDsRef.current = nodesDs
    edgesDsRef.current = edgesDs

    const network = new Network(
      container,
      { nodes: nodesDs, edges: edgesDs },
      getNetworkOptions('force', 0),
    )
    networkRef.current = network
    setNetworkReady(true)

    network.on('click', (params) => {
      if (params.nodes.length && onNodeClickRef.current) {
        const node = nodesRef.current.find((n) => n.id === params.nodes[0])
        if (node) onNodeClickRef.current(node)
      }
    })

    network.on('stabilizationIterationsDone', () => {
      stabilizingRef.current = false
      network.setOptions({ physics: { enabled: false } })
      captureNodePositionsRef.current()
      fitNetworkRef.current(false)
    })

    network.on('dragStart', () => {
      if (stabilizingRef.current) {
        network.stopSimulation()
        stabilizingRef.current = false
        network.setOptions({ physics: { enabled: false } })
      }
    })

    network.on('dragEnd', () => {
      captureNodePositionsRef.current()
    })

    let resizeTimer: ReturnType<typeof setTimeout> | undefined
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0]
      if (!entry) return

      const { width, height } = entry.contentRect
      const prev = containerSizeRef.current
      const becameVisible = (prev.width < 8 || prev.height < 8) && width >= 8 && height >= 8
      containerSizeRef.current = { width, height }

      if (resizeTimer) clearTimeout(resizeTimer)
      resizeTimer = setTimeout(() => {
        network.redraw()
        if (becameVisible && nodesRef.current.length) {
          applyGraphDataRef.current(false)
        } else if (nodesRef.current.length) {
          fitNetworkRef.current(false)
        }
      }, 120)
    })
    observer.observe(container)

    const rect = container.getBoundingClientRect()
    containerSizeRef.current = { width: rect.width, height: rect.height }

    return () => {
      observer.disconnect()
      if (resizeTimer) clearTimeout(resizeTimer)
      clearFitTimer()
      network.destroy()
      networkRef.current = null
      nodesDsRef.current = null
      edgesDsRef.current = null
      setNetworkReady(false)
    }
  }, [clearFitTimer])

  useEffect(() => {
    if (!networkReady || !nodes.length) return
    applyGraphData(false)
  }, [structureKey, networkReady, nodes.length, applyGraphData])

  useEffect(() => {
    if (!networkReady || !nodes.length) return
    applyVisualState()
  }, [search, selectedNodeId, networkReady, nodes.length, applyVisualState])

  const handleZoomIn = useCallback(() => {
    const scale = networkRef.current?.getScale() ?? 1
    networkRef.current?.moveTo({ scale: Math.min(scale * 1.25, 3), animation: false })
  }, [])

  const handleZoomOut = useCallback(() => {
    const scale = networkRef.current?.getScale() ?? 1
    networkRef.current?.moveTo({ scale: Math.max(scale * 0.8, 0.15), animation: false })
  }, [])

  const handleFit = useCallback(() => {
    fitNetwork(true)
  }, [fitNetwork])

  return (
    <div className="relative h-full min-h-[480px] w-full overflow-hidden">
      <div className="graph-grid-bg pointer-events-none absolute inset-0" />
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-accent/5 via-transparent to-transparent" />

      <GraphToolbar
        search={search}
        onSearchChange={setSearch}
        layout={layout}
        onLayoutChange={setLayout}
        onZoomIn={handleZoomIn}
        onZoomOut={handleZoomOut}
        onFit={handleFit}
        nodeCount={nodes.length}
        edgeCount={edges.length}
      />

      <div ref={containerRef} className="absolute inset-0 z-[1] cursor-grab active:cursor-grabbing" />

      {!nodes.length && (
        <div className="pointer-events-none absolute inset-0 z-[2] flex flex-col items-center justify-center gap-3">
          <div className="h-16 w-16 rounded-full border border-accent/30 bg-accent/10 shadow-glow animate-pulse-glow" />
          <p className="text-sm text-muted">暂无图谱数据，完成索引后将在此展示</p>
        </div>
      )}

      {nodes.length > 0 && <GraphLegend labels={uniqueLabels} />}

      {nodes.length > 0 && edges.length === 0 ? (
        <div className="pointer-events-none absolute bottom-14 right-4 z-10 rounded-lg border border-white/10 bg-black/40 px-3 py-1.5 text-[11px] text-muted">
          当前文档暂无关系边，已自动切换环形布局展示实体
        </div>
      ) : nodes.length > 0 ? (
        <div className="pointer-events-none absolute bottom-14 right-4 z-10 rounded-lg border border-accent/20 bg-accent/10 px-3 py-1.5 text-[11px] text-accent">
          拖拽画布平移 · 滚轮缩放 · 拖拽节点可调整位置
        </div>
      ) : null}
    </div>
  )
}
