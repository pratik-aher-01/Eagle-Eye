export default function StatsCard({ icon, label, value, unit, color }) {
  return (
    <div style={{
      background: '#0f1623', borderRadius: 10, padding: '12px 16px',
      border: '1px solid #1e2d4a',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8, color: '#445577' }}>
        {icon}
        <span style={{ fontSize: 9, letterSpacing: 2 }}>{label}</span>
      </div>
      <div style={{ fontSize: 26, fontWeight: 700, color, lineHeight: 1 }}>
        {value}<span style={{ fontSize: 11, color: '#445577', marginLeft: 2 }}>{unit}</span>
      </div>
    </div>
  )
}
