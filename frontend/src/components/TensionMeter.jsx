import { LineChart, Line, ResponsiveContainer, YAxis } from 'recharts'

export default function TensionMeter({ tension, level, color, history }) {
  const pct = Math.round(tension * 100)

  const chartData = history.slice(-40).map((h, i) => ({ i, v: h.v }))

  return (
    <div style={{
      background: '#0f1623', borderRadius: 12, padding: 20,
      border: `1px solid #1e2d4a`,
    }}>
      <p style={{ margin: '0 0 16px', fontSize: 11, color: '#445577', letterSpacing: 2 }}>TENSION SCORE</p>

      {/* Big number */}
      <div style={{ textAlign: 'center', marginBottom: 20 }}>
        <div style={{
          fontSize: 80, fontWeight: 700, lineHeight: 1,
          color: color,
          textShadow: `0 0 30px ${color}66`,
          transition: 'color 0.5s ease',
        }}>
          {pct}
        </div>
        <div style={{ fontSize: 11, color: '#445577', letterSpacing: 3, marginTop: 4 }}>/ 100</div>
      </div>

      {/* Progress arc (simple bar) */}
      <div style={{ background: '#0a0e17', borderRadius: 8, height: 8, marginBottom: 16 }}>
        <div style={{
          height: '100%', borderRadius: 8,
          width: `${pct}%`,
          background: `linear-gradient(90deg, #00ff88, ${color})`,
          transition: 'width 0.3s ease, background 0.5s ease',
          boxShadow: `0 0 10px ${color}66`,
        }} />
      </div>

      {/* Level badge */}
      <div style={{
        textAlign: 'center', padding: '6px 0',
        background: color + '15', border: `1px solid ${color}44`,
        borderRadius: 8, marginBottom: 16,
        fontSize: 13, fontWeight: 700, color, letterSpacing: 3,
      }}>
        {level}
      </div>

      {/* Mini sparkline */}
      <div style={{ height: 60 }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <YAxis domain={[0, 1]} hide />
            <Line type="monotone" dataKey="v" stroke={color} strokeWidth={1.5} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p style={{ margin: '4px 0 0', fontSize: 9, color: '#334455', letterSpacing: 1, textAlign: 'center' }}>
        LAST 40 FRAMES
      </p>
    </div>
  )
}
