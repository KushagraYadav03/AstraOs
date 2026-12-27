import React from 'react'

export function LineChart({
  data,
  valueKey = 'loss',
  color = '#22d3ee',
  height = 150,
}: {
  data: Array<Record<string, any>>
  valueKey?: string
  color?: string
  height?: number
}) {
  if (!data || data.length === 0) return <div className="muted">No curve data yet.</div>
  const values = data.map((d) => Number(d[valueKey] ?? 0))
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const w = 420
  const pad = 16
  const points = values
    .map((v, i) => {
      const x = pad + (i / Math.max(values.length - 1, 1)) * (w - pad * 2)
      const y = height - pad - ((v - min) / range) * (height - pad * 2)
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')

  return (
    <svg viewBox={`0 0 ${w} ${height}`} style={{ width: '100%', height }}>
      <line x1={pad} y1={height - pad} x2={w - pad} y2={height - pad} stroke="#1e2d4a" strokeWidth="1" />
      <line x1={pad} y1={pad} x2={pad} y2={height - pad} stroke="#1e2d4a" strokeWidth="1" />
      <polyline fill="none" stroke={color} strokeWidth="2.5" strokeLinejoin="round" points={points} />
      {values.map((v, i) => {
        const x = pad + (i / Math.max(values.length - 1, 1)) * (w - pad * 2)
        const y = height - pad - ((v - min) / range) * (height - pad * 2)
        return <circle key={i} cx={x} cy={y} r="3" fill={color} />
      })}
      <text x={pad + 4} y={pad + 8} fontSize="10" fill="#8ea3c3">{max.toFixed(3)}</text>
      <text x={pad + 4} y={height - pad - 4} fontSize="10" fill="#8ea3c3">{min.toFixed(3)}</text>
    </svg>
  )
}

export function AttentionHeatmap({
  matrix,
  labels,
}: {
  matrix: number[][]
  labels?: string[]
}) {
  if (!matrix || matrix.length === 0) return null
  const size = Math.min(matrix.length, 10)
  return (
    <div style={{ overflowX: 'auto' }}>
      <div style={{ display: 'inline-grid', gridTemplateColumns: `repeat(${size + 1}, 36px)`, gap: 2 }}>
        <div />
        {Array.from({ length: size }).map((_, j) => (
          <div key={`h-${j}`} style={{ fontSize: 9, color: '#8ea3c3', textAlign: 'center', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {labels?.[j]?.slice(0, 5) ?? j}
          </div>
        ))}
        {matrix.slice(0, size).map((row, i) => (
          <React.Fragment key={`r-${i}`}>
            <div style={{ fontSize: 9, color: '#8ea3c3', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 4, overflow: 'hidden' }}>
              {labels?.[i]?.slice(0, 5) ?? i}
            </div>
            {row.slice(0, size).map((val, j) => {
              const alpha = Math.min(1, Math.max(0.06, val * 1.4))
              return (
                <div
                  key={`c-${i}-${j}`}
                  title={`(${i},${j}): ${val.toFixed(3)}`}
                  style={{
                    height: 26,
                    borderRadius: 4,
                    background: `rgba(34, 211, 238, ${alpha.toFixed(2)})`,
                    display: 'grid',
                    placeItems: 'center',
                    fontSize: 9,
                    color: val > 0.45 ? '#050914' : '#e6edf7',
                    fontFamily: 'var(--font-mono)',
                  }}
                >
                  {val.toFixed(2)}
                </div>
              )
            })}
          </React.Fragment>
        ))}
      </div>
    </div>
  )
}

export function KnowledgeGraphSVG({
  nodes,
  edges,
}: {
  nodes: Array<{ id: string; label: string; weight: number }>
  edges: Array<{ source: string; target: string; weight: number }>
}) {
  if (!nodes.length) return <div className="muted">No entities extracted yet.</div>
  const w = 540
  const h = 280
  const cx = w / 2
  const cy = h / 2
  const radius = Math.min(w, h) * 0.37
  const capped = nodes.slice(0, 18)
  const pos: Record<string, { x: number; y: number }> = {}
  capped.forEach((n, i) => {
    const angle = (2 * Math.PI * i) / capped.length
    const r = radius * (i % 2 === 0 ? 1 : 0.72)
    pos[n.id] = { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) }
  })

  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{ width: '100%', height: 280, background: '#070c18', borderRadius: 10, border: '1px solid var(--border)' }}>
      {edges.map((e, i) => {
        const a = pos[e.source]
        const b = pos[e.target]
        if (!a || !b) return null
        return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="rgba(129,140,248,0.32)" strokeWidth={Math.min(3, 0.8 + e.weight * 0.6)} />
      })}
      {capped.map((n) => {
        const p = pos[n.id]
        const rad = Math.min(18, 8 + n.weight * 2.2)
        return (
          <g key={n.id}>
            <circle cx={p.x} cy={p.y} r={rad} fill="rgba(34,211,238,0.18)" stroke="#22d3ee" strokeWidth="1.5" />
            <text x={p.x} y={p.y + rad + 11} textAnchor="middle" fontSize="9.5" fill="#cbd5e1">
              {n.label.slice(0, 16)}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
