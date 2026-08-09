import { X, Bell } from 'lucide-react'

export default function AlertPanel({ alerts, onClear }) {
  const levelColors = {
    SAFE: '#00ff88', WATCH: '#ffdd00', WARNING: '#ff8800', ALERT: '#ff4400', CRITICAL: '#ff0000'
  }

  return (
    <div style={{
      background: '#0f1623', borderRadius: 12, padding: 16,
      border: '1px solid #1e2d4a', flex: 1, overflow: 'hidden',
      display: 'flex', flexDirection: 'column',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', marginBottom: 12 }}>
        <Bell size={14} color="#445577" />
        <p style={{ margin: '0 0 0 8px', fontSize: 11, color: '#445577', letterSpacing: 2, flex: 1 }}>
          ALERT LOG
        </p>
        {alerts.length > 0 && (
          <button onClick={onClear} style={{
            background: 'none', border: '1px solid #1e2d4a', color: '#445577',
            borderRadius: 6, padding: '2px 8px', cursor: 'pointer', fontSize: 10,
            letterSpacing: 1,
          }}>CLEAR</button>
        )}
      </div>

      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 6 }}>
        {alerts.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px 0', color: '#223355', fontSize: 11, letterSpacing: 1 }}>
            No alerts triggered
          </div>
        ) : (
          alerts.map(alert => (
            <div key={alert.id} style={{
              background: '#0a0e17', borderRadius: 8, padding: '8px 12px',
              border: `1px solid ${levelColors[alert.level]}33`,
              display: 'flex', alignItems: 'center', gap: 10,
              animation: 'slideIn 0.2s ease',
            }}>
              <span style={{ fontSize: 16 }}>{alert.emoji}</span>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: 11, fontWeight: 700, color: levelColors[alert.level], letterSpacing: 1 }}>
                    {alert.level}
                  </span>
                  <span style={{ fontSize: 9, color: '#334455' }}>
                    {new Date(alert.timestamp * 1000).toLocaleTimeString()}
                  </span>
                </div>
                <div style={{ fontSize: 10, color: '#556688', marginTop: 2 }}>
                  Tension: {Math.round(alert.tension * 100)}% · {alert.detections_count} person{alert.detections_count !== 1 ? 's' : ''}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
      <style>{`@keyframes slideIn { from{opacity:0;transform:translateY(-4px)} to{opacity:1;transform:translateY(0)} }`}</style>
    </div>
  )
}
