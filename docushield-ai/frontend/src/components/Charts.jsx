import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { RISK_COLORS } from '../utils/format.js'

const axis = { fontSize: 11, fill: '#64748b' }

export function RiskPie({ low, medium, high }) {
  const data = [
    { name: 'Low', value: low },
    { name: 'Medium', value: medium },
    { name: 'High', value: high },
  ].filter((d) => d.value > 0)
  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2}>
          {data.map((d) => (
            <Cell key={d.name} fill={RISK_COLORS[d.name]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  )
}

export function TimelineChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ left: -20 }}>
        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
        <XAxis dataKey="day" tick={axis} />
        <YAxis allowDecimals={false} tick={axis} />
        <Tooltip />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
        {['Low', 'Medium', 'High'].map((k) => (
          <Bar key={k} dataKey={k} stackId="a" fill={RISK_COLORS[k]} radius={k === 'High' ? [4, 4, 0, 0] : 0} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  )
}

export function SimpleBar({ data, x, y, color = '#2a8a65', height = 220, layout = 'horizontal' }) {
  const vertical = layout === 'vertical'
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout={layout} margin={{ left: vertical ? 40 : -20 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={!vertical} vertical={vertical} />
        {vertical ? (
          <>
            <XAxis type="number" allowDecimals={false} tick={axis} />
            <YAxis type="category" dataKey={x} tick={axis} width={150} />
          </>
        ) : (
          <>
            <XAxis dataKey={x} tick={axis} />
            <YAxis allowDecimals={false} tick={axis} />
          </>
        )}
        <Tooltip />
        <Bar dataKey={y} fill={color} radius={vertical ? [0, 4, 4, 0] : [4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export function ProbabilityBars({ probabilities }) {
  return (
    <div className="space-y-3">
      {['Low', 'Medium', 'High'].map((k) => {
        const v = probabilities?.[k] ?? 0
        return (
          <div key={k}>
            <div className="mb-1 flex justify-between text-xs">
              <span className="font-medium text-slate-600">{k}</span>
              <span className="text-slate-500">{(v * 100).toFixed(1)}%</span>
            </div>
            <div className="h-2 rounded-full bg-slate-100">
              <div className="h-2 rounded-full transition-all" style={{ width: `${v * 100}%`, background: RISK_COLORS[k] }} />
            </div>
          </div>
        )
      })}
    </div>
  )
}
