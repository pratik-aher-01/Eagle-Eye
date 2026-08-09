import { useState, useEffect, useRef } from 'react'
import { useWebSocket } from '../hooks/useWebSocket'
import { useAlerts } from '../hooks/useAlerts'
import { LineChart, Line, AreaChart, Area, ResponsiveContainer, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { 
  Shield, AlertTriangle, Camera, Activity, Bell, Zap, 
  Target, Users, Package, Crosshair, Cpu, Wifi, Volume2, VolumeX
} from 'lucide-react'

const WS_URL = 'ws://127.0.0.1:8000/ws'

// Dark-Mode Cyber Theme
const THEME = {
  bg: '#0A1428',
  panel: '#111C35',
  border: '#1E2D4A',
  text: '#E2E8F0',
  muted: '#64748B',
  accent: '#00AEEF'
}

const LEVELS = {
  SAFE:     { color: '#10B981', bg: 'rgba(16, 185, 129, 0.1)', border: '#047857', text: '#34D399', glow: 'drop-shadow(0 0 8px rgba(16,185,129,0.4))' },
  WATCH:    { color: '#F59E0B', bg: 'rgba(245, 158, 11, 0.1)', border: '#B45309', text: '#FBBF24', glow: 'drop-shadow(0 0 8px rgba(245,158,11,0.4))' },
  WARNING:  { color: '#F97316', bg: 'rgba(249, 115, 22, 0.1)', border: '#C2410C', text: '#FDBA74', glow: 'drop-shadow(0 0 8px rgba(249,115,22,0.4))' },
  ALERT:    { color: '#EF4444', bg: 'rgba(239, 68, 68, 0.1)',  border: '#B91C1C', text: '#FCA5A5', glow: 'drop-shadow(0 0 12px rgba(239,68,68,0.6))' },
  CRITICAL: { color: '#DC2626', bg: 'rgba(220, 38, 38, 0.2)',  border: '#991B1B', text: '#FECACA', glow: 'drop-shadow(0 0 16px rgba(220,38,38,0.8))' },
}

function getLevel(t) {
  if (t >= 0.90) return 'CRITICAL'
  if (t >= 0.70) return 'ALERT'
  if (t >= 0.50) return 'WARNING'
  if (t >= 0.30) return 'WATCH'
  return 'SAFE'
}

function StatBox({ label, value, color, icon: Icon, alert }) {
  return (
    <div style={{
      background: THEME.panel, borderRadius: 12, padding: '16px',
      border: `1px solid ${alert ? color : THEME.border}`, flex: 1,
      position: 'relative', overflow: 'hidden',
      boxShadow: alert ? `0 0 15px ${color}20 inset` : 'none',
      transition: 'all 0.3s ease'
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ fontSize: 11, color: THEME.muted, letterSpacing: 1.5, fontWeight: 600, marginBottom: 8 }}>
            {label}
          </div>
          <div style={{ fontSize: 28, fontWeight: 800, color: color || THEME.text, lineHeight: 1, fontFamily: "'Rajdhani', sans-serif" }}>
            {value}
          </div>
        </div>
        {Icon && (
          <div style={{ padding: 8, background: `${color || THEME.accent}15`, borderRadius: 8 }}>
            <Icon size={18} color={color || THEME.accent} />
          </div>
        )}
      </div>
      <div style={{ position: 'absolute', bottom: 0, left: 0, height: 3, width: '40%', background: color || THEME.accent, borderRadius: '0 4px 0 0' }} />
    </div>
  )
}

export default function Dashboard() {
  const { status, lastMessage, send } = useWebSocket(WS_URL)
  const { alerts, addAlert, clearAlerts } = useAlerts(200)

  const [tension, setTension]       = useState(0)
  const [fps, setFps]               = useState(0)
  const [frame, setFrame]           = useState(null)
  const [detections, setDetections] = useState([])
  const [sensitivity, setSens]      = useState(1.0)
  const [incidents, setIncidents]   = useState(0)
  const [weapon, setWeapon]         = useState(null)
  const [time, setTime]             = useState(new Date())
  const histRef                     = useRef([])
  const [abandoned, setAbandoned]   = useState([])
  const [capture, setCapture]       = useState(null)
  const [captures, setCaptures] = useState([])
  const [selectedCamera, setCamera] = useState("cam-01")
  // --- 🎙️ NEW VOICE ALERT SYSTEM ---
  const [voiceEnabled, setVoiceEnabled] = useState(false)
  const lastSpeechTime = useRef(0)
  
  const triggerVoiceAlert = (text) => {
    if (!voiceEnabled) return; // Don't speak if muted
    
    const now = Date.now();
    if (now - lastSpeechTime.current < 6000) return; // 6-second cooldown to stop spam

    lastSpeechTime.current = now;
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.volume = 1.0;
    utterance.rate = 1.1; // Make it sound slightly urgent
    
    const voices = window.speechSynthesis.getVoices();
    // Try to find a clear English voice
    const englishVoice = voices.find(v => v.lang.includes('en'));
    if (englishVoice) utterance.voice = englishVoice;

    window.speechSynthesis.speak(utterance);
  }
  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(t)
  }, [])

  useEffect(() => {
    if (!lastMessage) return

    if (lastMessage.capture) {
      setCapture(lastMessage.capture)
      setCaptures(prev => [lastMessage.capture, ...prev.slice(0, 9)])
    }
    
    // 👇 1. ADDED stance_detected HERE
    const { type, tension: t, fps: f, frame: fr, detections: d, alert, abandoned: ab, stance_detected } = lastMessage
    if (type !== 'frame') return
    
    setTension(t); setFps(f); setFrame(fr); setDetections(d || [])
    setAbandoned(ab || [])
    
    const w = (d || []).find(x => x.threat === 'primary' || x.threat === 'secondary')
    setWeapon(w || null)
    
    // --- 🎙️ TRIGGER VOICE ALERTS HERE ---
    if (w) {
      triggerVoiceAlert(`Alert! ${w.label} detected in sector.`);
    } else if (stance_detected) {
      // 👇 2. ADDED THE STANCE WARNING HERE
      triggerVoiceAlert(`Warning. Aggressive physical posture detected. Prepare for possible altercation.`);
    } else if (ab && ab.length > 0) {
      // Check for unattended bags
      const urgentBag = ab.find(x => x.urgency === 'HIGH' || x.urgency === 'MEDIUM');
      if (urgentBag) {
        triggerVoiceAlert(`Warning. Unattended ${urgentBag.label} detected.`);
      }
    }
    // ------------------------------------
    
    if (alert?.triggered) { setIncidents(p => p + 1); addAlert(alert) }
    histRef.current = [...histRef.current.slice(-80), { v: t }]
  }, [lastMessage, voiceEnabled]) // <-- Make sure to add voiceEnabled to dependencies

  const handleSens = v => { setSens(v); send({ type: 'set_sensitivity', value: v }) }

  const level   = getLevel(tension)
  const lc      = LEVELS[level]
  const pct     = Math.round(tension * 100)
  const isAlert = level === 'ALERT' || level === 'CRITICAL'
  const chartData = histRef.current.map((h, i) => ({ i, v: Math.round(h.v * 100) }))
  const persons = detections.filter(d => d.threat === 'person').length
  const threats = detections.filter(d => d.threat === 'primary' || d.threat === 'secondary').length

  return (
    <div style={{
      height: '100vh', width: '100vw', overflow: 'hidden',
      display: 'flex', flexDirection: 'column',
      background: THEME.bg,
      fontFamily: "'Inter', sans-serif",
      color: THEME.text,
    }}>

      {/* ── HEADER ── */}
      <header style={{
        height: 70, flexShrink: 0,
        background: '#060D1A',
        borderBottom: `1px solid ${THEME.border}`,
        display: 'flex', alignItems: 'center',
        padding: '0 24px', gap: 20,
      }}>
        {/* Branding WITH Logo */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <img 
            src="/eagle-eye.png" 
            alt="Eagle Eye Logo" 
            style={{ width: 44, height: 44, objectFit: 'contain' }} 
          />
          <div>
            <div style={{ fontSize: 22, fontWeight: 800, color: '#fff', letterSpacing: 2, lineHeight: 1 }}>
              EAGLE EYE
            </div>
            <div style={{ fontSize: 10, color: '#94A3B8', letterSpacing: 1.5, fontWeight: 600, marginTop: 4 }}>
              A.I. PUBLIC SAFETY SYSTEM
            </div>
          </div>
        </div>

        <div style={{ width: 1, height: 32, background: THEME.border, margin: '0 12px' }} />

        {/* Camera Dropdown Block */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Camera size={16} color={THEME.accent} />
          <select 
            value={selectedCamera}
            onChange={(e) => setCamera(e.target.value)}
            className="header-dropdown"
          >
            <option value="cam-01">CAM-01 · MAIN ENTRANCE</option>
            <option value="cam-02">CAM-02 · EAST WING</option>
            <option value="cam-03">CAM-03 · PARKING SECTOR</option>
          </select>
        </div>

        {/* 🎙️ Voice Alert Toggle Button */}
        <button
          onClick={() => setVoiceEnabled(!voiceEnabled)}
          style={{
            background: voiceEnabled ? 'rgba(16, 185, 129, 0.1)' : THEME.panel,
            border: `1px solid ${voiceEnabled ? '#10B981' : THEME.border}`,
            color: voiceEnabled ? '#10B981' : THEME.muted,
            padding: '8px 12px',
            borderRadius: '8px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            cursor: 'pointer',
            fontWeight: 700,
            fontSize: '11px',
            letterSpacing: '1px',
            transition: 'all 0.2s'
          }}
        >
          {voiceEnabled ? <Volume2 size={16} /> : <VolumeX size={16} />}
          {voiceEnabled ? 'VOICE ON' : 'VOICE OFF'}
        </button>

        <div style={{ flex: 1 }} />

        {/* Right Side Header Blocks (Incidents, FPS, Time, Status) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          
          {/* Incidents Block */}
          <div className="header-block">
            <div style={{ fontSize: 18, fontWeight: 700, color: incidents > 0 ? '#EF4444' : THEME.text, lineHeight: 1, fontFamily: "'Rajdhani', sans-serif" }}>
              {incidents}
            </div>
            <div className="header-block-label">INCIDENTS</div>
          </div>

          {/* FPS Block */}
          <div className="header-block">
            <div style={{ fontSize: 18, fontWeight: 700, color: THEME.accent, lineHeight: 1, fontFamily: "'Rajdhani', sans-serif" }}>
              {fps.toFixed(1)}
            </div>
            <div className="header-block-label">FPS</div>
          </div>

          {/* Time Block */}
          <div className="header-block" style={{ minWidth: 100 }}>
            <div style={{ fontSize: 18, fontWeight: 700, color: '#fff', lineHeight: 1, fontVariantNumeric: 'tabular-nums', fontFamily: "'Rajdhani', sans-serif" }}>
              {time.toLocaleTimeString('en-US', { hour12: false })}
            </div>
            <div className="header-block-label">
              {time.toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase()}
            </div>
          </div>

          {/* Connection Status */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 14px', background: THEME.panel, borderRadius: 8, border: `1px solid ${THEME.border}`, height: 44 }}>
            <div className={`pulse-dot ${status === 'connected' ? 'online' : 'offline'}`} />
            <span style={{ fontSize: 11, color: THEME.text, letterSpacing: 1, fontWeight: 600 }}>
              {status === 'connected' ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>
        </div>
      </header>

      {/* ── BODY ── */}
      <div style={{
        flex: 1, overflow: 'hidden',
        display: 'grid',
        gridTemplateColumns: '1fr 340px',
        gap: 16, padding: 16,
      }}>

        {/* ── LEFT COLUMN ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16, overflow: 'hidden', minHeight: 0 }}>

          {/* LIVE FEED W/ HUD */}
          <div style={{
            flex: 1, borderRadius: 16, overflow: 'hidden',
            position: 'relative', background: '#000', minHeight: 0,
            border: `2px solid ${isAlert ? lc.color : THEME.border}`,
            boxShadow: isAlert ? `0 0 30px ${lc.color}40` : 'none',
            transition: 'all 0.3s ease',
          }}>
            <div className="scanlines"></div>
            <div className="hud-corner top-left"></div>
            <div className="hud-corner top-right"></div>
            <div className="hud-corner bottom-left"></div>
            <div className="hud-corner bottom-right"></div>
            <div className="hud-crosshair"></div>

            <div style={{
              position: 'absolute', top: 16, left: 16, zIndex: 10,
              display: 'flex', alignItems: 'center', gap: 8,
              background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)',
              borderRadius: 8, padding: '6px 12px', border: '1px solid rgba(255,255,255,0.1)'
            }}>
              <div className="rec-dot" />
              <span style={{ fontSize: 11, color: '#fff', letterSpacing: 2.5, fontWeight: 700 }}>REC_01</span>
            </div>

            {weapon && (
              <div className="critical-banner">
                <Target size={16} color="#fff" className="spin-slow" />
                <span>{weapon.label.toUpperCase()} DETECTED IN SECTOR</span>
              </div>
            )}
            {abandoned.length > 0 && (
            <div style={{
              position: 'absolute', bottom: 16, left: 16, right: 16, zIndex: 10,
              background: 'rgba(146, 64, 14, 0.92)', backdropFilter: 'blur(4px)',
              border: '1px solid #FCD34D', borderRadius: 8, padding: '10px 16px',
              display: 'flex', alignItems: 'center', gap: 10,
              boxShadow: '0 0 20px rgba(245,158,11,0.4)',
            }}>
              <Package size={16} color="#FCD34D" />
              <div>
                <div style={{ fontSize: 12, color: '#FCD34D', fontWeight: 800, letterSpacing: 1.5 }}>
                  UNATTENDED OBJECT — {abandoned[0].urgency} PRIORITY
                </div>
                <div style={{ fontSize: 10, color: '#FDE68A', marginTop: 2 }}>
                  {abandoned[0].message}
                </div>
              </div>
            </div>
          )}

            {frame ? (
              <img
                src={`data:image/jpeg;base64,${frame}`}
                alt="live stream"
                style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block', filter: 'contrast(1.1) brightness(1.1)' }}
              />
            ) : (
              <div style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16 }}>
                <Activity size={48} color={THEME.border} />
                <span style={{ fontSize: 14, color: THEME.muted, letterSpacing: 3, fontFamily: "'Rajdhani', sans-serif" }}>INITIALIZING SENSOR MATRIX...</span>
              </div>
            )}
          </div>

          {/* STAT CARDS ROW */}
          <div style={{ display: 'flex', gap: 16, flexShrink: 0 }}>
            <StatBox label="ACTIVE SUBJECTS" value={persons} color={THEME.accent} icon={Users} />
            <StatBox label="THREAT VECTORS" value={threats} color={threats > 0 ? '#EF4444' : THEME.muted} icon={Target} alert={threats > 0} />
            <StatBox label="UNATTENDED BAGGAGE" value={abandoned.length} color={abandoned.length > 0 ? '#F59E0B' : THEME.muted} icon={Package} alert={abandoned.length > 0} />
          </div>

          {/* SENSITIVITY CONTROLS */}
          <div style={{
            flexShrink: 0, background: THEME.panel,
            borderRadius: 12, padding: '16px 20px',
            border: `1px solid ${THEME.border}`,
            display: 'flex', alignItems: 'center', gap: 20,
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Crosshair size={16} color={THEME.accent} />
              <span style={{ fontSize: 11, fontWeight: 700, color: THEME.text, letterSpacing: 1.5 }}>DETECTION SENSITIVITY</span>
            </div>
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 12 }}>
              <span style={{ fontSize: 10, color: THEME.muted, letterSpacing: 1 }}>MIN</span>
              <input 
                type="range" min="0.5" max="2.0" step="0.1" value={sensitivity}
                onChange={e => handleSens(parseFloat(e.target.value))}
                className="cyber-slider"
              />
              <span style={{ fontSize: 10, color: THEME.muted, letterSpacing: 1 }}>MAX</span>
            </div>
            <div style={{ background: '#0A1428', padding: '6px 12px', borderRadius: 6, border: `1px solid ${THEME.border}` }}>
              <span style={{ fontSize: 14, fontWeight: 800, color: THEME.accent, fontFamily: "'Rajdhani', sans-serif" }}>
                {sensitivity.toFixed(1)}x
              </span>
            </div>
          </div>
        </div>

        {/* ── RIGHT COLUMN (SPLIT INTO FIXED AND SCROLLABLE) ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16, overflow: 'hidden', minHeight: 0 }}>

          {/* -- PINNED / FIXED TOP SECTION -- */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16, flexShrink: 0 }}>
            
            {/* TENSION SCORE CARD */}
            <div style={{
              background: THEME.panel, borderRadius: 16, padding: '20px',
              border: `1px solid ${lc.border}`, position: 'relative', overflow: 'hidden',
              boxShadow: `0 8px 32px ${lc.bg}`
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <span style={{ fontSize: 11, color: THEME.muted, letterSpacing: 2, fontWeight: 700 }}>SYSTEM TENSION</span>
                <div style={{
                  padding: '4px 12px', background: lc.bg, borderRadius: 4,
                  border: `1px solid ${lc.color}40`, color: lc.color,
                  fontSize: 10, fontWeight: 800, letterSpacing: 2
                }}>
                  {level}
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'baseline', gap: 4 }}>
                <span style={{ fontSize: 64, fontWeight: 800, lineHeight: 0.9, color: lc.text, filter: lc.glow, fontFamily: "'Rajdhani', sans-serif" }}>
                  {pct}
                </span>
                <span style={{ fontSize: 16, color: THEME.muted, fontWeight: 600 }}>%</span>
              </div>
              <div style={{ display: 'flex', gap: 4, marginTop: 16, height: 8 }}>
                {[...Array(10)].map((_, i) => (
                  <div key={i} style={{
                    flex: 1, borderRadius: 2,
                    background: (i + 1) * 10 <= pct 
                      ? (i < 5 ? '#10B981' : i < 8 ? '#F59E0B' : '#EF4444') 
                      : THEME.border,
                    transition: 'all 0.3s ease'
                  }} />
                ))}
              </div>
            </div>

            {/* LIVE GRAPH WITH GRID */}
            <div style={{
              background: THEME.panel, borderRadius: 16, padding: '16px',
              border: `1px solid ${THEME.border}`,
            }}>
              <div style={{ fontSize: 11, color: THEME.muted, letterSpacing: 2, fontWeight: 700, marginBottom: 12 }}>
                TENSION HISTORY
              </div>
              <div style={{ height: 80, marginLeft: -10 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData}>
                    <defs>
                      <linearGradient id="colorTension" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor={lc.color} stopOpacity={0.3}/>
                        <stop offset="95%" stopColor={lc.color} stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke="#1E2D4A" strokeDasharray="3 3" vertical={false} />
                    <YAxis domain={[0, 100]} hide />
                    <Tooltip 
                      contentStyle={{ background: THEME.panel, border: `1px solid ${THEME.border}`, borderRadius: 8 }}
                      itemStyle={{ color: lc.text }}
                      labelStyle={{ display: 'none' }}
                    />
                    <Area type="monotone" dataKey="v" stroke={lc.color} strokeWidth={2} fillOpacity={1} fill="url(#colorTension)" isAnimationActive={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* ACTIVE DETECTIONS */}
            <div style={{
              background: THEME.panel, borderRadius: 16, padding: '16px',
              border: `1px solid ${THEME.border}`,
            }}>
              <div style={{ fontSize: 11, color: THEME.muted, letterSpacing: 2, fontWeight: 700, marginBottom: 12 }}>
                LIVE TELEMETRY
              </div>
              {detections.length === 0 ? (
                <div style={{ fontSize: 12, color: THEME.muted, textAlign: 'center', padding: '6px 0', fontStyle: 'italic' }}>
                  No active signatures
                </div>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                  {detections.slice(0, 6).map((det, i) => {
                    const c = det.threat === 'primary' ? '#EF4444' : det.threat === 'secondary' ? '#F59E0B' : THEME.accent
                    return (
                      <div key={i} className="telemetry-pill" style={{ borderColor: `${c}40`, background: `${c}10` }}>
                        <div style={{ width: 6, height: 6, borderRadius: '50%', background: c, boxShadow: `0 0 6px ${c}` }} />
                        <span style={{ fontSize: 10, fontWeight: 700, color: '#fff', flex: 1, letterSpacing: 0.5 }}>
                          {det.label.toUpperCase()}
                        </span>
                        <span style={{ fontSize: 10, color: c, fontFamily: "'Rajdhani', sans-serif", fontWeight: 700 }}>
                          {Math.round(det.conf * 100)}%
                        </span>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </div>

          {/* -- SCROLLABLE BOTTOM SECTION (Logs & Captures) -- */}
          <div className="custom-scrollbar" style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 16, paddingRight: 4 }}>
            
            {/* FORENSIC INCIDENT CAPTURE */}
            {captures.map((cap, idx) => (
              <div key={idx} className="capture-card">
                <div className="capture-header">
                  <AlertTriangle size={14} color="#EF4444" />
                  <span>FORENSIC CAPTURE #{cap.capture_id}</span>
                  <div style={{flex:1}}/>
                  <span className="capture-time">{cap.timestamp_str}</span>
                </div>
                
                <div style={{ display: 'flex', gap: 12, padding: 12 }}>
                  {cap.person_crop && (
                    <div style={{ flex: 1.5, position: 'relative' }}>
                      <div className="crop-label">SUBJECT_IDENT</div>
                      <img src={`data:image/jpeg;base64,${cap.person_crop}`} className="crop-image primary" alt="Subject" />
                    </div>
                  )}
                  {cap.face_crop && (
                    <div style={{ flex: 1, position: 'relative' }}>
                      <div className="crop-label">FACIAL_ID</div>
                      <img src={`data:image/jpeg;base64,${cap.face_crop}`} className="crop-image secondary" alt="Face" />
                    </div>
                  )}
                </div>
                <div className="capture-footer">
                  ⚠ THREAT: {cap.weapon?.toUpperCase() || 'UNKNOWN'} DETECTED
                </div>
              </div>
            ))}

            {/* ALERT LOG */}
            <div style={{
              background: THEME.panel, borderRadius: 16,
              border: `1px solid ${THEME.border}`, display: 'flex',
              flexDirection: 'column', minHeight: 200, 
            }}>
              <div style={{
                padding: '16px', flexShrink: 0,
                borderBottom: `1px solid ${THEME.border}`,
                display: 'flex', alignItems: 'center',
              }}>
                <Bell size={14} color={THEME.muted} />
                <span style={{ fontSize: 11, color: THEME.text, letterSpacing: 2, fontWeight: 700, marginLeft: 8, flex: 1 }}>
                  SYSTEM LOGS
                </span>
                {alerts.length > 0 && (
                  <button onClick={clearAlerts} className="clear-btn">
                    PURGE
                  </button>
                )}
              </div>

              <div style={{ padding: '12px', display: 'flex', flexDirection: 'column', gap: 8 }}>
                {alerts.length === 0 ? (
                  <div style={{ textAlign: 'center', padding: '30px 0', color: THEME.muted, fontSize: 12 }}>
                    Log is currently empty.
                  </div>
                ) : (
                  alerts.map(alert => {
                    const ac = LEVELS[alert.level] || LEVELS.SAFE
                    return (
                      <div key={alert.id} style={{
                        padding: '10px 14px', borderRadius: 8,
                        background: 'rgba(0,0,0,0.2)', borderLeft: `3px solid ${ac.color}`,
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                          <span style={{ fontSize: 11, fontWeight: 800, color: ac.text, letterSpacing: 1 }}>
                            {alert.level} ALARM
                          </span>
                          <span style={{ fontSize: 10, color: THEME.muted, fontFamily: "'Rajdhani', sans-serif" }}>
                            {new Date(alert.timestamp * 1000).toLocaleTimeString('en-US', { hour12: false })}
                          </span>
                        </div>
                        <div style={{ fontSize: 11, color: THEME.muted }}>
                          Tension spiked to <span style={{color: '#fff'}}>{Math.round(alert.tension * 100)}%</span> with {alert.detections_count} active subjects.
                        </div>
                      </div>
                    )
                  })
                )}
              </div>
            </div>

          </div>
        </div>
      </div>

      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Rajdhani:wght@500;600;700&display=swap');
        
        * { box-sizing: border-box; margin: 0; padding: 0; }
        
        @keyframes pulse-ring { 
          0% { transform: scale(0.8); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); } 
          70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); } 
          100% { transform: scale(0.8); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); } 
        }
        @keyframes flash-red { 0%,100%{background: #EF4444} 50%{background: #7F1D1D} }
        @keyframes scan { 0% { top: 0; } 100% { top: 100%; } }
        @keyframes spin-slow { 100% { transform: rotate(360deg); } }

        /* UI Blocks */
        .header-dropdown {
          background: ${THEME.panel}; color: #fff;
          border: 1px solid ${THEME.border}; padding: 8px 12px;
          border-radius: 8px; outline: none; cursor: pointer;
          font-size: 11px; font-weight: 700; letter-spacing: 1px;
          font-family: 'Inter', sans-serif;
        }
        
        .header-block {
          background: ${THEME.panel}; border: 1px solid ${THEME.border};
          border-radius: 8px; padding: 6px 16px;
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          height: 44px; min-width: 80px;
        }
        .header-block-label {
          font-size: 9px; color: ${THEME.muted}; letter-spacing: 1px; margin-top: 2px; font-weight: 600;
        }

        .pulse-dot { width: 8px; height: 8px; border-radius: 50%; }
        .pulse-dot.online { background: #10B981; animation: pulse-ring 2s infinite; }
        .pulse-dot.offline { background: #EF4444; }
        .rec-dot { width: 8px; height: 8px; border-radius: 50%; animation: flash-red 1.5s infinite; }
        .spin-slow { animation: spin-slow 4s linear infinite; }

        /* HUD Overlays */
        .scanlines {
          position: absolute; top: 0; left: 0; width: 100%; height: 100%; z-index: 5;
          background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(255,255,255,0) 50%, rgba(0,0,0,0.1) 50%, rgba(0,0,0,0.1));
          background-size: 100% 4px; pointer-events: none; opacity: 0.3;
        }
        .scanlines::after {
          content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 2px;
          background: ${THEME.accent}; opacity: 0.5; animation: scan 6s linear infinite;
        }
        .hud-corner {
          position: absolute; width: 30px; height: 30px; z-index: 10;
          border: 2px solid ${THEME.accent}; opacity: 0.7; pointer-events: none;
        }
        .top-left { top: 16px; left: 16px; border-right: none; border-bottom: none; }
        .top-right { top: 16px; right: 16px; border-left: none; border-bottom: none; }
        .bottom-left { bottom: 16px; left: 16px; border-right: none; border-top: none; }
        .bottom-right { bottom: 16px; right: 16px; border-left: none; border-top: none; }

        .hud-crosshair {
          position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
          width: 40px; height: 40px; z-index: 5; pointer-events: none; opacity: 0.3;
          background: 
            linear-gradient(to right, transparent 48%, ${THEME.accent} 48%, ${THEME.accent} 52%, transparent 52%),
            linear-gradient(to bottom, transparent 48%, ${THEME.accent} 48%, ${THEME.accent} 52%, transparent 52%);
        }

        .critical-banner {
          position: absolute; top: 16px; right: 16px; z-index: 10;
          background: rgba(220,38,38,0.9); backdrop-filter: blur(4px);
          border: 1px solid #FECACA; border-radius: 8px; padding: 8px 16px;
          display: flex; align-items: center; gap: 10px;
          font-size: 11px; color: #fff; font-weight: 800; letter-spacing: 1.5px;
          box-shadow: 0 0 20px rgba(220,38,38,0.6);
        }

        /* Capture Card */
        .capture-card {
          background: #1A0B0B; border-radius: 12px; border: 1px solid #991B1B;
          flex-shrink: 0; overflow: hidden; position: relative;
        }
        .capture-card::before { content: ''; position: absolute; top: 0; left: 0; width: 4px; height: 100%; background: #EF4444; }
        .capture-header {
          padding: 10px 12px; border-bottom: 1px solid rgba(239,68,68,0.2);
          display: flex; align-items: center; gap: 8px;
          font-size: 10px; color: #FCA5A5; letter-spacing: 2px; font-weight: 700; background: rgba(239,68,68,0.1);
        }
        .capture-time { font-family: 'Rajdhani', sans-serif; color: #F87171; font-size: 12px; }
        .crop-label {
          position: absolute; top: 4px; left: 4px; background: rgba(0,0,0,0.8);
          padding: 2px 6px; font-size: 8px; color: ${THEME.accent}; letter-spacing: 1px; z-index: 2;
        }
        .crop-image { width: 100%; border-radius: 4px; display: block; filter: grayscale(20%) contrast(1.2); }
        .crop-image.primary { border: 1px solid rgba(255,255,255,0.2); }
        .crop-image.secondary { border: 1px solid #EF4444; box-shadow: 0 0 10px rgba(239,68,68,0.3); }
        .capture-footer {
          padding: 8px 12px; background: rgba(239,68,68,0.15);
          font-size: 11px; color: #FECACA; font-weight: 700; letter-spacing: 1px; text-align: center;
        }

        /* Forms & Inputs */
        .cyber-slider {
          flex: 1; -webkit-appearance: none; height: 4px; background: ${THEME.border};
          border-radius: 2px; outline: none;
        }
        .cyber-slider::-webkit-slider-thumb {
          -webkit-appearance: none; width: 16px; height: 16px; border-radius: 50%;
          background: ${THEME.accent}; cursor: pointer; box-shadow: 0 0 10px ${THEME.accent};
        }
        .clear-btn {
          background: transparent; border: 1px solid ${THEME.border}; color: ${THEME.muted};
          border-radius: 4px; padding: 4px 10px; cursor: pointer;
          font-size: 9px; font-weight: 700; letter-spacing: 1px; transition: all 0.2s;
        }
        .clear-btn:hover { background: rgba(255,255,255,0.05); color: #fff; }

        .telemetry-pill { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 6px; border: 1px solid; }

        /* Scrollbars */
        .custom-scrollbar::-webkit-scrollbar { width: 4px; }
        .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: ${THEME.border}; border-radius: 3px; }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: ${THEME.muted}; }
      `}</style>
    </div>
  )
}