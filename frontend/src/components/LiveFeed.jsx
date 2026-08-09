export default function LiveFeed({ frame, detections, alertLevel, levelColor }) {
  return (
    <div style={{
      background: '#0f1623',
      borderRadius: 12,
      border: `1px solid ${alertLevel !== 'SAFE' ? levelColor : '#1e2d4a'}`,
      overflow: 'hidden',
      position: 'relative',
      boxShadow: alertLevel === 'ALERT' || alertLevel === 'CRITICAL'
        ? `0 0 30px ${levelColor}44` : 'none',
      transition: 'all 0.3s ease',
    }}>
      {/* Feed label */}
      <div style={{
        position: 'absolute', top: 12, left: 12, zIndex: 10,
        background: '#00000088', borderRadius: 6, padding: '4px 10px',
        display: 'flex', alignItems: 'center', gap: 8,
      }}>
        <div style={{
          width: 8, height: 8, borderRadius: '50%', background: '#ff3333',
          animation: 'pulse 1s infinite',
        }} />
        <span style={{ fontSize: 11, letterSpacing: 2, color: '#ccd' }}>LIVE</span>
      </div>

      {/* Alert badge */}
      {alertLevel !== 'SAFE' && (
        <div style={{
          position: 'absolute', top: 12, right: 12, zIndex: 10,
          background: levelColor + '22', border: `1px solid ${levelColor}`,
          borderRadius: 6, padding: '4px 12px',
          fontSize: 11, letterSpacing: 2, color: levelColor, fontWeight: 700,
        }}>
          {alertLevel}
        </div>
      )}

      {/* Video frame */}
      {frame ? (
        <img
          src={`data:image/jpeg;base64,${frame}`}
          alt="Live feed"
          style={{ width: '100%', display: 'block', maxHeight: 480, objectFit: 'cover' }}
        />
      ) : (
        <div style={{
          height: 360, display: 'flex', alignItems: 'center', justifyContent: 'center',
          flexDirection: 'column', gap: 12, color: '#334466',
        }}>
          <div style={{ fontSize: 48 }}>📷</div>
          <p style={{ margin: 0, fontSize: 12, letterSpacing: 2 }}>AWAITING CAMERA STREAM</p>
          <p style={{ margin: 0, fontSize: 10, color: '#223355' }}>Connect IP Webcam and start backend</p>
        </div>
      )}

      <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }`}</style>
    </div>
  )
}
