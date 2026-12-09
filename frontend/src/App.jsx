import projectLogo from './brand/e2c.png';
import groupLogo from './brand/lenlu.png';
import Models from './Models.jsx';
import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix leaflet icon issue in React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

/* ============================================================================
   IBVAP integrated frontend — SENTINEL-3B theme (LocateAnything-3B/frontend.html)
   + live-stream ops (WebSocket /ws/stream, cameras, geofence, alerts, stats)
   + still-image recon (POST /api/detect, canvas boxes, manifest, crop inspector)
   ============================================================================ */

const cn = (...classes) => classes.filter(Boolean).join(' ');

const AVAILABLE_PROMPTS = [
  { key: 'human', label: 'Human Detection & Tracking' },
  { key: 'vehicle', label: 'Vehicle Classification' },
  { key: 'face', label: 'Face Detection' },
  { key: 'anpr', label: 'License Plate Detection' },
  { key: 'suspicious', label: 'Suspicious Activity / Object' },
  { key: 'night_time', label: 'Night-Time Filter' },
];

const SPECTRUM_FILTERS = [
  { value: 'filter-standard', label: 'Normal Visible Spectrum (Standard RGB)' },
  { value: 'filter-flir', label: 'Thermal Infrared (Black-Hot FLIR)' },
  { value: 'filter-flir-white', label: 'Thermal Infrared (White-Hot FLIR)' },
  { value: 'filter-ironbow', label: 'Multi-Spectral Radiometric (Ironbow)' },
  { value: 'filter-nvg', label: 'Electro-Optical Image Intensifier (NVG Gen-3)' },
  { value: 'filter-fusion', label: 'Sensor Fusion (Edge-Contour Heat Overlay)' },
];

/* ---------------- HEX Decoder ---------------- */
function decodeHexToIp(hex) {
  try {
    const cleanHex = hex.trim().toUpperCase();
    if (cleanHex.length !== 8) return null;
    const octets = [];
    for (let i = 0; i < 8; i += 2) {
      octets.push(parseInt(cleanHex.substr(i, 2), 16));
    }
    if (octets.some(isNaN)) return null;
    return octets.join('.');
  } catch (e) { return null; }
}

/* ---------------- Landing Page ---------------- */
function LandingPage({ onConnect }) {
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [connecting, setConnecting] = useState(false);

  const handleConnect = async (e) => {
    e.preventDefault();
    setError('');
    const ip = decodeHexToIp(code.trim());
    if (!ip) {
      setError('Invalid Hex Code Format');
      return;
    }
    
    const apiUrl = `http://${ip}:8000`;
    setConnecting(true);
    
    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 5000);
      const res = await fetch(`${apiUrl}/api/health`, { signal: controller.signal });
      clearTimeout(timeout);
      
      if (res.ok) {
        onConnect(apiUrl, `ws://${ip}:8000/ws/stream`);
      } else {
        throw new Error('Server returned error');
      }
    } catch (err) {
      setConnecting(false);
      setError('CONNECTION_FAILED');
    }
  };

  return (
    <div style={{ position: 'fixed', inset: 0, background: 'linear-gradient(135deg, #101828, #1d2939)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'var(--font-ui)' }}>
      <div style={{ background: '#ffffff', padding: 40, borderRadius: 12, width: 400, maxWidth: '90%', boxShadow: '0 20px 40px rgba(0,0,0,0.3)', textAlign: 'center' }}>
        <img src={projectLogo} alt="E2C Smart India Hackathon" style={{ height: 50, marginBottom: 20 }} />
        <h2 style={{ fontSize: 18, color: '#101828', marginBottom: 5 }}>SENTINEL C2 NETWORK</h2>
        <p style={{ fontSize: 12, color: '#667085', marginBottom: 25 }}>Authentication Required</p>
        
        {error === 'CONNECTION_FAILED' ? (
          <div style={{ background: '#fef3f2', border: '1px solid #fecdca', padding: 15, borderRadius: 8, marginBottom: 20 }}>
            <h3 style={{ fontSize: 14, color: '#b42318', margin: '0 0 5px 0' }}>Server Unavailable</h3>
            <p style={{ fontSize: 12, color: '#d92d20', margin: '0 0 15px 0' }}>Could not reach the server at the decoded IP. The server might be offline.</p>
            <a href="mailto:admin@example.com?subject=Start%20CCTV%20Server&body=Please%20start%20the%20SENTINEL%20server.%20I%20am%20trying%20to%20connect%20to%20the%20dashboard." 
               style={{ display: 'inline-block', background: '#b42318', color: '#fff', padding: '8px 16px', borderRadius: 4, textDecoration: 'none', fontSize: 12, fontWeight: 600 }}>
              ✉ Notify Admin to Start Server
            </a>
            <button onClick={() => setError('')} style={{ display: 'block', width: '100%', marginTop: 10, background: 'none', border: 'none', color: '#667085', fontSize: 12, cursor: 'pointer' }}>Try Again</button>
          </div>
        ) : (
          <form onSubmit={handleConnect}>
            <div style={{ textAlign: 'left', marginBottom: 20 }}>
              <label style={{ display: 'block', fontSize: 11, fontWeight: 600, color: '#344054', marginBottom: 5 }}>NETWORK HOST CODE</label>
              <input 
                type="text" 
                value={code} 
                onChange={e => setCode(e.target.value)}
                placeholder="Enter Hex Code..." 
                style={{ width: '100%', padding: '10px 12px', border: '1px solid #d0d5dd', borderRadius: 6, fontSize: 14, outline: 'none' }} 
                autoFocus
                required
              />
              {error && <div style={{ color: '#d92d20', fontSize: 11, marginTop: 5 }}>{error}</div>}
            </div>
            <button type="submit" disabled={connecting || !code.trim()} style={{ width: '100%', padding: 12, background: 'var(--intel-blue)', color: '#fff', border: 'none', borderRadius: 6, fontSize: 14, fontWeight: 600, cursor: (connecting || !code.trim()) ? 'not-allowed' : 'pointer', opacity: (connecting || !code.trim()) ? 0.7 : 1 }}>
              {connecting ? 'Establishing Link...' : 'Connect to Feed'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

/* ---------------- Audio feedback (SENTINEL chirp, lazy AudioContext) -------- */
function useChirp(mutedRef) {
  const ctxRef = useRef(null);
  return useCallback((type = 'click') => {
    if (mutedRef.current) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!ctxRef.current) ctxRef.current = new AC();
      const audioCtx = ctxRef.current;
      if (audioCtx.state === 'suspended') audioCtx.resume();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      if (type === 'click') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(1400, audioCtx.currentTime);
        gain.gain.setValueAtTime(0.015, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.03);
        osc.start(); osc.stop(audioCtx.currentTime + 0.03);
      } else if (type === 'lock') {
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(800, audioCtx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(1200, audioCtx.currentTime + 0.08);
        gain.gain.setValueAtTime(0.03, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.09);
        osc.start(); osc.stop(audioCtx.currentTime + 0.09);
      } else if (type === 'alert') {
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(320, audioCtx.currentTime);
        gain.gain.setValueAtTime(0.03, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.12);
        osc.start(); osc.stop(audioCtx.currentTime + 0.12);
      }
      osc.connect(gain);
      gain.connect(audioCtx.destination);
    } catch (e) { /* audio is best-effort */ }
  }, [mutedRef]);
}

function threatOf(areaPct) {
  if (areaPct > 15) return { cls: 'threat-high', label: 'PRIORITY' };
  if (areaPct > 5) return { cls: 'threat-med', label: 'WATCH' };
  return { cls: 'threat-low', label: 'NOMINAL' };
}

/* ================= Small themed primitives ================= */
function SentinelToggle({ checked, onChange, label, disabled }) {
  return (
    <label
      className={cn('sentinel-toggle', disabled && 'sentinel-toggle-disabled')}
      onClick={(e) => { e.preventDefault(); if (!disabled) onChange(!checked); }}
      onKeyDown={(e) => { if (!disabled && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); onChange(!checked); } }}
      role="switch"
      aria-checked={checked}
      aria-label={label}
      tabIndex={disabled ? -1 : 0}
    >
      <span className={cn('sentinel-toggle-track', checked && 'sentinel-toggle-on')} aria-hidden="true">
        <span className="sentinel-toggle-thumb" />
      </span>
      {label && <span className="sentinel-toggle-label">{label}</span>}
    </label>
  );
}

function Modal({ isOpen, onClose, title, children, footer }) {
  if (!isOpen) return null;
  return (
    <div className="sentinel-modal-overlay" onClick={onClose}>
      <div className="sentinel-modal" onClick={(e) => e.stopPropagation()}>
        <div className="panel-title"><span>{title}</span><button className="btn-secondary" style={{ width: 'auto', padding: '3px 10px' }} onClick={onClose} aria-label="Close">X</button></div>
        <div className="panel-body">{children}</div>
        {footer && <div className="panel-body" style={{ borderTop: '1px solid var(--border)', paddingTop: 12 }}>{footer}</div>}
      </div>
    </div>
  );
}

/* ================= MAIN APP ================= */
export default function App() {
  /* ---- live stream state (from React app) ---- */
  const [frame, setFrame] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [config, setConfig] = useState({
    prompts: { human: true, vehicle: true, face: true, anpr: true, suspicious: false, night_time: false },
    geofence: [],
    camera_id: null,
    inference_mode: 'fast',
    detection_style: 'standard',
    confidence_threshold: 0.5,
    tracking_enabled: true,
    recording: false,
  });
  const [cameras, setCameras] = useState([]);
  const [activeCameraId, setActiveCameraId] = useState(null);
  const [systemStats, setSystemStats] = useState({ fps: 0, frames_processed: 0, total_detections: 0, avg_inference_ms: 0, detections: 0, tracks: 0, inference_ms: 0, inference_available: false });
  const [connectionState, setConnectionState] = useState('connecting');
  const [time, setTime] = useState(new Date().toISOString().substring(11, 19) + ' UTC');
  const [isDrawing, setIsDrawing] = useState(false);
  const [search, setSearch] = useState('');
  const [alertQuery, setAlertQuery] = useState('');
  const [wireStart, setWireStart] = useState(null);
  const [alertFilter, setAlertFilter] = useState('ALL');
  const [cameraModal, setCameraModal] = useState({ open: false, editing: null });
  const [settingsModal, setSettingsModal] = useState(false);
  const [backendOnline, setBackendOnline] = useState(false);
  const [systemLog, setSystemLog] = useState('SYSTEM INITIALIZED // WAITING FOR SENSOR DATA INPUT');
  
  // Connection targets set by Landing Page
  const desktop = location.pathname.startsWith('/desktop/');
  const [showModels, setShowModels] = useState(false);
  const [apiBaseUrl, setApiBaseUrl] = useState(desktop ? location.origin : null);
  const [wsBaseUrl, setWsBaseUrl] = useState(desktop ? 'ws://' + location.host + '/ws/stream' : null);
  
  const wsRef = useRef(null);
  const configRef = useRef(config);

  /* ---- SENTINEL still-image recon state ---- */
  const [sourceMode, setSourceMode] = useState('live'); // 'live' | 'image'
  const [imageFile, setImageFile] = useState(null);
  const [imageURL, setImageURL] = useState('');
  const [imageDims, setImageDims] = useState({ w: 0, h: 0 });
  const [query, setQuery] = useState('person');
  const [confGate, setConfGate] = useState(0.25);
  const [spectrum, setSpectrum] = useState('filter-standard');
  const [detections, setDetections] = useState(null); // {query, boxes:[{x1,y1,x2,y2}], latency_ms}
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [inferRunning, setInferRunning] = useState(false);
  const [hudState, setHudState] = useState('Ready');
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isMuted, setIsMuted] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('sentinel-theme') || 'clear');
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('sentinel-theme', theme);
  }, [theme]);
  const [cropPreview, setCropPreview] = useState('');
  const [targetMetrics, setTargetMetrics] = useState(null);
  const [analyticsMode, setAnalyticsMode] = useState("balanced");
  const [modelProfile, setModelProfile] = useState("yolo_nano_fast");
  const [analyticsRunning, setAnalyticsRunning] = useState(false);

  const mutedRef = useRef(false);
  const chirp = useChirp(mutedRef);
  const fileInputRef = useRef(null);
  const sourceImgRef = useRef(null);
  const mainCanvasRef = useRef(null);
  const canvasHostRef = useRef(null);
  const cropCanvasRef = useRef(null);
  const dragRef = useRef({ dragging: false, sx: 0, sy: 0 });


  const filteredBoxes = useMemo(() => {
    if (!detections?.boxes) return [];
    return detections.boxes.filter((b) => (b.confidence ?? 0.95) >= confGate);
  }, [detections, confGate]);

  /* ---- clock ---- */
  useEffect(() => {
    const t = setInterval(() => setTime(new Date().toISOString().substring(11, 19) + ' UTC'), 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => { configRef.current = config; }, [config]);
  useEffect(() => { mutedRef.current = isMuted; }, [isMuted]);

  /* ---- backend health watchdog (SENTINEL heartbeat, /api path) ---- */
  useEffect(() => {
    if (!apiBaseUrl) return;
    let alive = true;
    const check = async () => {
      try {
        const r = await fetch(`${apiBaseUrl}/api/health`);
        if (!r.ok) throw new Error(String(r.status));
        if (alive) setBackendOnline(true);
      } catch (e) { if (alive) setBackendOnline(false); }
    };
    check();
    const t = setInterval(check, 5000);
    return () => { alive = false; clearInterval(t); };
  }, [apiBaseUrl]);

  /* ---- cameras ---- */
  const requestCameras = useCallback(async () => {
    if (!apiBaseUrl) return;
    try {
      const r = await fetch(`${apiBaseUrl}/api/cameras`, {headers: {Authorization: "Bearer admin_secret"}});
      if (!r.ok) throw new Error(`Camera request failed: ${r.status}`);
      const data = await r.json();
      setCameras(data.cameras || []);
    } catch (e) { console.error('Camera request failed:', e); }
  }, [apiBaseUrl]);

  /* ---- WebSocket live stream ---- */
  useEffect(() => {
    if (!wsBaseUrl) return;
    let reconnectTimer;
    let disposed = false;
    const connect = () => {
      const socket = new WebSocket(wsBaseUrl);
      wsRef.current = socket;
      setConnectionState('connecting');
      socket.onopen = () => {
        setConnectionState('connected');
        setSystemLog('LIVE STREAM LINK ESTABLISHED // RECEIVING TACTICAL FEED');
        socket.send(JSON.stringify({ config: configRef.current }));
        requestCameras();
      };
socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          // Handle new live detection metadata protocol v1.0
          if (data.type === "live_detection" && data.version === "1.0") {
            // Update frame if present
            if (data.frame) setFrame(`data:image/jpeg;base64,${data.frame}`);
            
            // Update alerts
            if (data.alerts && data.alerts.length > 0) {
              setAlerts((prev) => [...data.alerts.map(a => ({ ...a, timestamp: a.timestamp || data.timestamp_utc })), ...prev].slice(0, 500));
              chirp('alert');
            }
            
            // Update system stats from metrics
            if (data.metrics) {
              const metrics = data.metrics;
              setSystemStats((prev) => ({
                ...prev,
                fps: metrics.source_fps || prev.fps,
                avg_inference_ms: metrics.inference_ms || prev.avg_inference_ms,
                detections: metrics.track_count || 0,
                tracks: metrics.track_count || 0,
                inference_ms: metrics.inference_ms || prev.inference_ms,
              }));
            }
            
            // Update from tracks if present
            if (data.tracks && data.tracks.length > 0) {
              setSystemStats((prev) => ({
                ...prev,
                detections: data.tracks.length,
                tracks: data.tracks.length,
              }));
            }
            
            setSystemLog(`LIVE DETECTION // ${data.camera_id} // ${data.tracks?.length || 0} objects detected`);
            return;
          }
          
          // Original protocol handling
          if (data.frame) setFrame(`data:image/jpeg;base64,${data.frame}`);
          if (data.alerts && data.alerts.length > 0) {
            setAlerts((prev) => [...data.alerts.map(a => ({ ...a, timestamp: a.timestamp || Date.now() / 1000 })), ...prev].slice(0, 500));
            chirp('alert');
          }
          if (data.stats) setSystemStats((prev) => ({ ...prev, ...data.stats }));
          if (data.config) setConfig(data.config);
          if (data.cameras) {
            setCameras(data.cameras);
            setActiveCameraId((prev) => prev || data.cameras[0]?.id || null);
          }
        } catch (e) { console.error('WS parse error:', e); }
      };
      socket.onerror = () => setConnectionState('error');
      socket.onclose = () => {
        if (!disposed) {
          setConnectionState('offline');
          setSystemLog('STREAM LINK LOST // AUTO-RECONNECT IN 3S');
          reconnectTimer = window.setTimeout(connect, 3000);
        }
      };
    };
    connect();
    return () => { disposed = true; window.clearTimeout(reconnectTimer); wsRef.current?.close(); };
  }, [requestCameras, chirp, wsBaseUrl]);

  const onConfigChange = useCallback((updates) => {
    setConfig((prev) => {
      const next = { ...prev, ...updates };
      if (updates.prompts) next.prompts = { ...prev.prompts, ...updates.prompts };
      return next;
    });
  }, []);

  useEffect(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify({ config }));
  }, [config]);

  /* ---- camera handlers ---- */
  const handleCameraSelect = useCallback((id) => {
    setActiveCameraId(id);
    setFrame(null);
    onConfigChange({ camera_id: id });
    setSystemLog(`CAMERA SWITCH // ${id}`);
  }, [onConfigChange]);

  const handleSaveCamera = useCallback((form) => {
    if (!apiBaseUrl) return;
    const payload = {
      source: form.sourceType === 'webcam' ? Number(form.source) : form.source,
      camera_id: form.camera_id || undefined,
      name: form.name || undefined,
      username: form.username || undefined,
      password: form.password || undefined,
      fps_target: Number(form.fps_target) || 30,
      resolution: form.resolution,
    };
    const method = form.camera_id && cameraModal.editing ? 'PUT' : 'POST';
    const url = method === 'PUT' ? `${apiBaseUrl}/api/cameras/${encodeURIComponent(form.camera_id)}` : `${apiBaseUrl}/api/cameras`;
    fetch(url, { method, headers: { Authorization: 'Bearer admin_secret', 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      .then((r) => { if (!r.ok) throw new Error(`Camera save failed: ${r.status}`); return requestCameras(); })
      .then(() => setSystemLog('CAMERA REGISTRY UPDATED'))
      .catch((e) => { console.error('Save camera failed:', e); setSystemLog(`CAMERA SAVE FAULT // ${e.message}`); });
  }, [cameraModal.editing, requestCameras, apiBaseUrl]);

  const handleRemoveCamera = useCallback((id) => {
    if (!window.confirm('Remove this camera?')) return;
    fetch(`${apiBaseUrl}/api/cameras/${encodeURIComponent(id)}`, { method: 'DELETE', headers: {Authorization: 'Bearer admin_secret'} })
      .then((r) => { if (!r.ok) throw new Error(`Remove failed: ${r.status}`); return requestCameras(); })
      .then(() => setSystemLog(`CAMERA REMOVED // ${id}`))
      .catch((e) => console.error('Remove camera failed:', e));
  }, [requestCameras, apiBaseUrl]);

  /* ---- SENTINEL: file handling ---- */
  const handleFile = useCallback((input) => {
    const file = input.files?.[0];
    if (!file) return;
    setImageFile(file);
    const url = URL.createObjectURL(file);
    setImageURL((prev) => { if (prev) URL.revokeObjectURL(prev); return url; });
    setDetections(null);
    setSelectedIndex(-1);
    setTargetMetrics(null);
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setHudState('Ready');
    chirp('click');
  }, [chirp]);

  const onSourceImgLoad = useCallback(() => {
    const img = sourceImgRef.current;
    if (!img) return;
    setImageDims({ w: img.naturalWidth, h: img.naturalHeight });
    setSystemLog(`FRAME MOUNTED // ${imageFile?.name || 'image'} // ${img.naturalWidth}x${img.naturalHeight}px`);
    fitCanvasToScreen();
  }, [imageFile]);

  /* ---- SENTINEL: canvas viewport ---- */
  const fitCanvasToScreen = useCallback(() => {
    const canvas = mainCanvasRef.current;
    const host = canvasHostRef.current;
    const img = sourceImgRef.current;
    if (!canvas || !host || !img || !img.complete || img.naturalWidth === 0) return;
    const hostW = host.clientWidth;
    const hostH = host.clientHeight;
    if (!hostW || !hostH) return;
    const imgRatio = img.naturalWidth / img.naturalHeight;
    const hostRatio = hostW / hostH;
    if (hostRatio > imgRatio) {
      canvas.height = hostH;
      canvas.width = Math.round(hostH * imgRatio);
    } else {
      canvas.width = hostW;
      canvas.height = Math.round(hostW / imgRatio);
    }
    renderCanvas();
  }, []);

  useEffect(() => {
    window.addEventListener('resize', fitCanvasToScreen);
    return () => window.removeEventListener('resize', fitCanvasToScreen);
  }, [fitCanvasToScreen]);

  const resetCanvasView = useCallback(() => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
    fitCanvasToScreen();
    chirp('click');
  }, [fitCanvasToScreen, chirp]);

  const stepZoom = useCallback((factor) => {
    setZoom((z) => {
      const nz = Math.min(Math.max(0.8, z * factor), 10);
      if (nz <= 1) setPan({ x: 0, y: 0 });
      return nz;
    });
    chirp('click');
  }, [chirp]);

  const renderCanvas = useCallback(() => {
    const canvas = mainCanvasRef.current;
    const img = sourceImgRef.current;
    if (!canvas || !img || !img.src || canvas.width === 0) return;
    const ctx = canvas.getContext('2d');
    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.translate(pan.x, pan.y);
    ctx.scale(zoom, zoom);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    if (filteredBoxes.length > 0) {
      const q = (detections?.query || query).toUpperCase();
      filteredBoxes.forEach((b) => {
        const origIdx = detections.boxes.indexOf(b);
        const x = (b.x1 / 1000) * canvas.width;
        const y = (b.y1 / 1000) * canvas.height;
        const w = ((b.x2 - b.x1) / 1000) * canvas.width;
        const h = ((b.y2 - b.y1) / 1000) * canvas.height;
        const isSel = origIdx === selectedIndex;
        const stroke = isSel ? '#3b82f6' : '#22c55e';
        ctx.strokeStyle = stroke;
        ctx.lineWidth = (isSel ? 2 : 1) / zoom;
        ctx.strokeRect(x, y, w, h);
        const corner = Math.min(8 / zoom, w / 4, h / 4);
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1.5 / zoom;
        ctx.beginPath();
        ctx.moveTo(x, y + corner); ctx.lineTo(x, y); ctx.lineTo(x + corner, y);
        ctx.moveTo(x + w - corner, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + corner);
        ctx.moveTo(x, y + h - corner); ctx.lineTo(x, y + h); ctx.lineTo(x + corner, y + h);
        ctx.moveTo(x + w - corner, y + h); ctx.lineTo(x + w, y + h); ctx.lineTo(x + w, y + h - corner);
        ctx.stroke();
        const label = `#${origIdx + 1} ${q}`;
        const fontSize = Math.max(10 / zoom, 8);
        ctx.font = `600 ${fontSize}px Inter, sans-serif`;
        const textW = ctx.measureText(label).width;
        ctx.fillStyle = stroke;
        ctx.fillRect(x, Math.max(0, y - 16 / zoom), textW + 8 / zoom, 16 / zoom);
        ctx.fillStyle = '#ffffff';
        ctx.fillText(label, x + 4 / zoom, Math.max(fontSize, y - 4 / zoom));
      });
    }
    ctx.restore();
  }, [filteredBoxes, detections, selectedIndex, zoom, pan, query]);

  useEffect(() => { renderCanvas(); }, [renderCanvas, imageURL]);

  /* canvas pan/zoom gestures */
  const onWheel = useCallback((e) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? 1.15 : 0.85;
    setZoom((z) => {
      const nz = Math.min(Math.max(0.8, z * delta), 10);
      if (nz <= 1) setPan({ x: 0, y: 0 });
      return nz;
    });
  }, []);

  const onMouseDown = useCallback((e) => {
    if (zoom > 1) dragRef.current = { dragging: true, sx: e.clientX - pan.x, sy: e.clientY - pan.y };
  }, [zoom, pan]);

  useEffect(() => {
    const move = (e) => {
      if (dragRef.current.dragging) setPan({ x: e.clientX - dragRef.current.sx, y: e.clientY - dragRef.current.sy });
    };
    const up = () => { dragRef.current.dragging = false; };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', up);
    return () => { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); };
  }, []);

  /* ---- SENTINEL: inference dispatch ---- */
  const executeInference = useCallback(async () => {
    if (!apiBaseUrl || !imageFile || !query.trim() || inferRunning) return;
    setInferRunning(true);
    setHudState('Processing...');
    setSystemLog('DISPATCHING PAYLOAD TO NEURAL INFERENCE ENGINE...');
    chirp('click');
    const t0 = performance.now();
    const formData = new FormData();
    formData.append('query', query);
    formData.append('image', imageFile);
    formData.append('inference_mode', config.inference_mode || 'fast');
    formData.append('detection_style', config.detection_style || 'standard');
    try {
      let response = await fetch(`${apiBaseUrl}/api/detect`, { method: 'POST', body: formData });
      if (response.status === 404) response = await fetch(`${apiBaseUrl}/detect`, { method: 'POST', body: formData });
      if (!response.ok) throw new Error((await response.json()).detail || response.statusText);
      const data = await response.json();
      const elapsed = Math.round(performance.now() - t0);
      setDetections({ ...data, latency_ms: data.latency_ms ?? elapsed });
      setSelectedIndex(-1);
      setTargetMetrics(null);
      setHudState(data.boxes?.length ? 'Active Tracking' : 'No Signatures');
      setSystemLog(`SUCCESS: ${data.boxes?.length || 0} SIGNATURES DETECTED IN ${elapsed}MS`);
      chirp('lock');
    } catch (err) {
      setHudState('Fault');
      setSystemLog(`INFERENCE FAULT: ${err.message}`);
      chirp('alert');
    } finally {
      setInferRunning(false);
    }
  }, [imageFile, query, inferRunning, chirp, apiBaseUrl, config.inference_mode, config.detection_style]);

  /* ---- SENTINEL: manifest + inspector ---- */
  const focusTarget = useCallback((idx) => {
    if (!detections?.boxes?.[idx]) return;
    setSelectedIndex(idx);
    chirp('click');
    const b = detections.boxes[idx];
    const img = sourceImgRef.current;
    if (!img || !img.naturalWidth) return;
    const pixelW = Math.round(((b.x2 - b.x1) / 1000) * img.naturalWidth);
    const pixelH = Math.round(((b.y2 - b.y1) / 1000) * img.naturalHeight);
    const areaPct = (((b.x2 - b.x1) * (b.y2 - b.y1)) / 10000);
    const estDist = Math.max(5, (100 - areaPct) * 1.8);
    setTargetMetrics({ dims: `${pixelW} x ${pixelH} px`, dist: `${estDist.toFixed(1)} m`, area: `${areaPct.toFixed(1)} %`, threat: areaPct > 15 ? 'HIGH (CLOSE)' : 'MONITORED' });
    const crop = cropCanvasRef.current;
    if (crop) {
      const cctx = crop.getContext('2d');
      crop.width = Math.max(1, pixelW);
      crop.height = Math.max(1, pixelH);
      const sx = (b.x1 / 1000) * img.naturalWidth;
      const sy = (b.y1 / 1000) * img.naturalHeight;
      cctx.clearRect(0, 0, crop.width, crop.height);
      cctx.drawImage(img, sx, sy, pixelW, pixelH, 0, 0, pixelW, pixelH);
    }
    renderCanvas();
  }, [detections, chirp, renderCanvas]);

  /* ---- SENTINEL: exports ---- */
  const exportManifestJSON = useCallback(() => {
    if (!detections) return;
    const blob = new Blob([JSON.stringify(detections, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `SENTINEL_MISSION_${Date.now()}.json`;
    a.click();
    chirp('click');
  }, [detections, chirp]);

  const exportManifestCSV = useCallback(() => {
    if (!detections?.boxes) return;
    let csv = 'Index,Class,X1,Y1,X2,Y2,Width,Height\n';
    detections.boxes.forEach((b, i) => {
      csv += `${i + 1},${detections.query},${b.x1},${b.y1},${b.x2},${b.y2},${b.x2 - b.x1},${b.y2 - b.y1}\n`;
    });
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `SENTINEL_MANIFEST_${Date.now()}.csv`;
    a.click();
    chirp('click');
  }, [detections, chirp]);

  const captureSnapshot = useCallback(() => {
    const canvas = mainCanvasRef.current;
    if (!canvas || canvas.width === 0) return;
    const a = document.createElement('a');
    a.href = canvas.toDataURL('image/png');
    a.download = `SURVEILLANCE_CAPTURE_${Date.now()}.png`;
    a.click();
    chirp('click');
  }, [chirp]);

  const snapshotLive = useCallback(() => {
    if (!frame) return;
    const a = document.createElement('a');
    a.href = frame;
    a.download = `snapshot_${Date.now()}.jpg`;
    a.click();
    chirp('click');
  }, [frame, chirp]);

  const exportAlerts = useCallback(() => {
    const blob = new Blob([JSON.stringify(alerts, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'ibvap_alerts.json';
    a.click();
    chirp('click');
  }, [alerts, chirp]);

  const startAnalytics = async (restart = false) => {
    const ids = {yolo_nano_fast: 'yolov8n', yolo_small_balanced: 'yolov8s', yolo_medium_accuracy: 'yolov8m', yolo_ultra_accurate: 'yolov8m', locate: 'LocateAnything-3B'};
    try {
      if (restart === true) {
        const stopped = await fetch(apiBaseUrl + '/api/models/' + ids[modelProfile] + '/stop', {method: 'POST', headers: {Authorization: 'Bearer admin_secret'}});
        if (!stopped.ok) throw Error('Could not stop detector for restart');
        setAnalyticsRunning(false);
      }
      const r = await fetch(apiBaseUrl + '/api/models/' + ids[modelProfile] + '/start', {method: 'POST', headers: {Authorization: 'Bearer admin_secret'}});
      const data = await r.json();
      if (!r.ok) throw Error(data.detail);
      onConfigChange({inference_enabled: true, analytics_mode: analyticsMode});
      setAnalyticsRunning(true);
      setSystemLog(data.message);
    } catch (e) { setSystemLog(e.message); }
  };
  const stopAnalytics = () => { onConfigChange({inference_enabled: false}); setAnalyticsRunning(false); };
  const restartAnalytics = () => startAnalytics(true);

  const clearDetections = useCallback(() => {
    setDetections(null);
    setSelectedIndex(-1);
    setTargetMetrics(null);
    const crop = cropCanvasRef.current;
    if (crop) crop.getContext('2d').clearRect(0, 0, crop.width, crop.height);
    setSystemLog('DATA PURGED // OPERATIONAL BUFFER RESET');
    renderCanvas();
    chirp('click');
  }, [renderCanvas, chirp]);

  const handleDeduplicate = useCallback(async () => {
    if (!detections || inferRunning) return;
    setInferRunning(true);
    setSystemLog('DISPATCHING DEDUPLICATION PAYLOAD TO BACKEND...');
    chirp('click');
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/detections/deduplicate`, {
        method: 'POST',
        headers: { Authorization: 'Bearer admin_secret', 'Content-Type': 'application/json' },
        body: JSON.stringify({ detections: detections.boxes, query: detections.query })
      });
      if (!response.ok) throw new Error(`Deduplication failed: ${response.status}`);
      const result = await response.json();
      setSystemLog(`SUCCESS: ${result.deduplicated.length} detections after NMS`);
      chirp('lock');
      // Optionally update state with deduplicated results
      const dedupedBoxes = result.deduplicated.map((b) => ({
        x1: b.x1, y1: b.y1, x2: b.x2, y2: b.y2, confidence: b.confidence, label: b.label
      }));
      setDetections({ ...detections, boxes: dedupedBoxes, dedupedCount: result.deduplicated.length });
    } catch (err) {
      setSystemLog(`DEDUPLICATION FAULT: ${err.message}`);
      chirp('alert');
    } finally {
      setInferRunning(false);
    }
  }, [detections, inferRunning, apiBaseUrl, chirp, renderCanvas]);

  /* ---- live geofence drawing ---- */
  const liveImgRef = useRef(null);
  const geoCanvasRef = useRef(null);
  const [liveImgReady, setLiveImgReady] = useState(false);

  const drawGeofenceOverlay = useCallback(() => {
    const canvas = geoCanvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width === 0) return;
    canvas.width = rect.width;
    canvas.height = rect.height;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const img = liveImgRef.current;
    if (config.geofence.length > 0 && img?.naturalWidth) {
      const imageRect = img.getBoundingClientRect();
      const scale = Math.min(imageRect.width / img.naturalWidth, imageRect.height / img.naturalHeight);
      const iw = img.naturalWidth * scale;
      const ih = img.naturalHeight * scale;
      const ox = imageRect.left - rect.left + (imageRect.width - iw) / 2;
      const oy = imageRect.top - rect.top + (imageRect.height - ih) / 2;
      ctx.strokeStyle = 'rgba(239,68,68,0.85)';
      ctx.fillStyle = 'rgba(239,68,68,0.15)';
      ctx.lineWidth = 2;
      ctx.setLineDash(isDrawing ? [8, 4] : []);
      ctx.beginPath();
      config.geofence.forEach((p, i) => {
        const x = ox + p[0] * iw;
        const y = oy + p[1] * ih;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.setLineDash([]);
      config.geofence.forEach((p) => {
        const x = ox + p[0] * iw;
        const y = oy + p[1] * ih;
        ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fillStyle = '#ef4444'; ctx.fill();
        ctx.strokeStyle = '#fff'; ctx.lineWidth = 2; ctx.stroke();
      });
    }
  }, [config.geofence, isDrawing]);

  useEffect(() => { drawGeofenceOverlay(); }, [drawGeofenceOverlay, liveImgReady, frame]);

  const onLiveOverlayClick = useCallback((e) => {
    if (!isDrawing || !liveImgRef.current?.naturalWidth) return;
    const canvas = geoCanvasRef.current;
    const canvasRect = canvas.getBoundingClientRect();
    const imageRect = liveImgRef.current.getBoundingClientRect();
    const scale = Math.min(imageRect.width / liveImgRef.current.naturalWidth, imageRect.height / liveImgRef.current.naturalHeight);
    const iw = liveImgRef.current.naturalWidth * scale;
    const ih = liveImgRef.current.naturalHeight * scale;
    const ox = imageRect.left - canvasRect.left + (imageRect.width - iw) / 2;
    const oy = imageRect.top - canvasRect.top + (imageRect.height - ih) / 2;
    const x = (e.clientX - canvasRect.left - ox) / iw;
    const y = (e.clientY - canvasRect.top - oy) / ih;
    if (x >= 0 && x <= 1 && y >= 0 && y <= 1) {
      if (isDrawing === 'wire') {
        if (!wireStart) { setWireStart([x, y]); setSystemLog('Click the tripwire endpoint'); }
        else {
          onConfigChange({tripwires: [...(config.tripwires || []), [wireStart, [x, y]]]});
          setWireStart(null); setIsDrawing(false);
        }
      } else onConfigChange({ geofence: [...config.geofence, [x, y]] });
      chirp('click');
    }
  }, [isDrawing, wireStart, config.tripwires, config.geofence, onConfigChange, chirp]);

  const importProfiles = async (event) => {
    const files = [...event.target.files];
    event.target.value = '';
    if (!files.length) return;
    try {
      const terms = [];
      for (const file of files) {
        const data = JSON.parse(await file.text());
        const values = Array.isArray(data) ? data : [data.query];
        if (!values.length || values.some(v => typeof v !== 'string' || !v.trim())) {
          throw Error('Use a JSON array of descriptions or an object with a query field');
        }
        terms.push(...values.map(v => v.trim()));
      }
      const prompt = [...new Set(terms)].join(', ');
      setQuery(prompt);
      onConfigChange({custom_prompt: prompt});
      setSystemLog('Imported detection profile: ' + prompt);
    } catch (e) { setSystemLog('Profile import failed: ' + e.message); }
  };

  /* ---- misc handlers ---- */
  const handleDismissAlert = useCallback((alert) => {
    setAlerts((prev) => prev.filter((a) => a !== alert));
  }, []);

  const toggleMute = useCallback(() => {
    setIsMuted((m) => !m);
    chirp('click');
  }, [chirp]);

  const activeCamera = cameras.find((c) => c.id === activeCameraId);
  const runDisabled = !imageFile || !query.trim() || inferRunning;
  const visibleAlerts = alerts.filter(a => (alertFilter === 'ALL' || a.severity === alertFilter) && [a.message, a.type, a.object_id].join(' ').toLowerCase().includes(alertQuery.trim().toLowerCase()));

  if (!apiBaseUrl) {
    return <LandingPage onConnect={(api, ws) => { setApiBaseUrl(api); setWsBaseUrl(ws); }} />;
  }

  if (showModels) return <Models api={apiBaseUrl} close={() => setShowModels(false)} onDetectorChange={(id, running) => {
    const profiles = {yolov8n: 'yolo_nano_fast', yolov8s: 'yolo_small_balanced', yolov8m: 'yolo_medium_accuracy', 'LocateAnything-3B': 'locate'};
    setModelProfile(profiles[id]);
    setAnalyticsRunning(running);
    onConfigChange({inference_enabled: running});
  }} />;
  return (
    <>
      <Modal isOpen={!!cropPreview} title="Target crop" onClose={() => setCropPreview('')}>
        <img src={cropPreview || undefined} alt="Selected target" style={{maxWidth:'100%',maxHeight:'70vh'}} />
      </Modal>
      <header>
        <div className="nav-brand" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <img src={projectLogo} alt="E2C Smart India Hackathon" style={{ height: 30, objectFit: 'contain' }} />
          <div><strong>E2C Sentinel CCTV</strong><small style={{display: 'block'}}>A digital product of</small></div>
          <img src={groupLogo} alt="Lenlu Groups" style={{width: 92, borderRadius: 4}} />
        </div>
        <div className="header-meta">{desktop && <button className="btn-secondary" onClick={async () => {
          try {
            const response = await fetch('/desktop-setup', {method: 'POST', headers: {'X-Sentinel-Setup': '1'}});
            if (!response.ok) throw Error('Could not open requirements setup');
            setSystemLog('Requirements setup opened. Follow progress in the setup window.');
          } catch (error) { setSystemLog(error.message); }
        }}>Install requirements</button>}<button className="btn-secondary" onClick={() => setShowModels(true)}>Local models</button>
          <button className="btn-secondary" onClick={() => setTheme(theme === 'clear' ? 'original' : 'clear')}>
            Theme · {theme === 'clear' ? 'Clear' : 'Classic'}
          </button>
          <div className="meta-tag">
            <span>Role · Admin</span>
          </div>
          <div className="meta-tag">
            <span className="indicator-dot" id="systemDot" style={backendOnline ? undefined : { background: 'var(--status-red)', boxShadow: '0 0 0 3px rgba(198,40,40,0.10)' }} />
            <span id="systemStatus">{backendOnline ? 'ENGINE ONLINE' : 'BACKEND OFFLINE'}</span>
          </div>
          <div className="meta-tag"><span>LINK: <b>{connectionState.toUpperCase()}</b></span></div>
          <div className="meta-tag"><span>PORT: <b>8000</b></span></div>
          <div className="meta-tag"><span id="systemClock">{time}</span></div>
        </div>
      </header>

      <div className="workspace-grid">
        {/* ============ LEFT: controls & ingestion ============ */}
        <aside className="sidebar" aria-label="Controls">
          <div className="panel-block">
            <div className="panel-title"><span>OPTICAL SOURCE &amp; SENSOR PIPELINE</span></div>
            <div className="panel-body">
              <div className="field">
                <label>Source Mode</label>
                <div className="presets-row" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}>
                  <button className="btn-chip" style={sourceMode === 'live' ? { color: 'var(--intel-blue)', borderColor: '#a9c4ed', background: '#edf4ff' } : undefined} onClick={() => { setSourceMode('live'); chirp('click'); }}>Live Stream</button>
                  <button className="btn-chip" style={sourceMode === 'image' ? { color: 'var(--intel-blue)', borderColor: '#a9c4ed', background: '#edf4ff' } : undefined} onClick={() => { setSourceMode('image'); chirp('click'); }}>Still Image</button>
                </div>
              </div>

              {sourceMode === 'live' ? (
                <>
                  <div className="field">
                    <label>Active Camera</label>
                    <select value={activeCameraId || ''} onChange={(e) => handleCameraSelect(e.target.value)}>
                      <option value="" disabled>Select camera</option>
                      {cameras.map((c) => (
                        <option key={c.id} value={c.id}>{c.name} ({Number(c.fps || 0).toFixed(1)} FPS)</option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label>Camera Registry</label>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 150, overflowY: 'auto' }}>
                      {cameras.length === 0 && <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>No cameras configured</span>}
                      {cameras.map((c) => (
                        <div key={c.id} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11 }}>
                          <span className="indicator-dot" style={!c.healthy ? { background: 'var(--status-red)', boxShadow: 'none' } : undefined} />
                          <button className="btn-chip" style={{ flex: 1, textAlign: 'left' }} onClick={() => handleCameraSelect(c.id)} title={c.source_type}>{c.name}</button>
                          <button className="btn-secondary" style={{ width: 'auto', padding: '4px 8px' }} onClick={() => setCameraModal({ open: true, editing: c })} title="Edit">E</button>
                          <button className="btn-secondary" style={{ width: 'auto', padding: '4px 8px' }} onClick={() => handleRemoveCamera(c.id)} title="Remove">X</button>
                        </div>
                      ))}
</div>
          </div>

          {/* Live Analytics Controls Panel */}
          <div className="panel-block">
            <div className="panel-title">
              <span>LIVE ANALYTICS CONTROLS</span>
              <span className={cn('badge', systemStats.inference_available ? 'badge-green' : 'badge-gray')}>
                {systemStats.inference_available ? 'ACTIVE' : 'INACTIVE'}
              </span>
            </div>
            <div className="panel-body">
              <div className="field">
                <label>Detection Mode</label>
                <select value={analyticsMode} onChange={(e) => setAnalyticsMode(e.target.value)}>
                  <option value="fast">Fast - Multiple streams, basic tracking</option>
                  <option value="balanced">Balanced - Recommended default</option>
                  <option value="accurate">Accurate - Important cameras, enhanced detection</option>
                  <option value="forensic">Forensic - Recorded video analysis</option>
                  <option value="demo">Demo - Fallback mode (no GPU required)</option>
                </select>
              </div>
              <div className="field">
                <label>Model Profile</label>
                <select value={modelProfile} onChange={(e) => setModelProfile(e.target.value)}>
                  <option value="yolo_nano_fast">yolo_nano_fast (nano, 640p)</option>
                  <option value="yolo_small_balanced">yolo_small_balanced (small, balanced)</option>
                  <option value="yolo_medium_accuracy">yolo_medium_accuracy (medium, accurate)</option>
                  <option value="yolo_ultra_accurate">yolo_ultra_accurate (ultra, all features)</option>
                  <option value="locate">NVIDIA LocateAnything-3B (local)</option>
                </select>
              </div>
              <div className="field">
                <label>Enabled Classes</label>
                <div style={{ maxHeight: 120, overflowY: 'auto' }}>
                  {["person", "car", "truck", "bus", "motorcycle", "backpack", "handbag"].map((cls) => (
                    <label key={cls} className="checkbox-inline">
                      <input
                        type="checkbox"
                        checked={(config.enabled_classes ?? ["person"]).includes(cls)}
                        onChange={(e) => onConfigChange({ enabled_classes: e.target.checked ? [...(config.enabled_classes ?? ["person"]), cls] : (config.enabled_classes ?? ["person"]).filter(c => c !== cls) })}
                      />{cls}
                    </label>
                  ))}
                  <label key="all" className="checkbox-inline">
                    <input
                      type="checkbox"
                      checked={config.enabled_classes?.length === 7}
                      onChange={(e) => onConfigChange({ enabled_classes: e.target.checked ? ["person", "car", "truck", "bus", "motorcycle", "backpack", "handbag"] : [] })}
                    />All
                  </label>
                </div>
                <small className="form-text text-muted">
                  Select which classes the detector should identify.
                </small>
              </div>
              <div className="field">
                <label>Confidence Threshold</label>
                <input
                  type="range"
                  min="0.1"
                  max="0.9"
                  step="0.05"
                  value={Number(config.confidence_threshold) || 0.25}
                  onChange={(e) => onConfigChange({ confidence_threshold: parseFloat(e.target.value) })}
                  className="range-input"
                />
                <span className="form-text small-text">
                  Lower = more detections, higher = fewer false positives
                </span>
              </div>
              <div className="field">
                <label>Detection Interval</label>
                <input
                  type="number"
                  min="1"
                  max="10"
                  value={config.detection_interval || 1}
                  onChange={(e) => onConfigChange({ detection_interval: parseInt(e.target.value) })}
                  className="range-input"
                />
                <span className="form-text small-text">
                  Detect every N frames. Higher = less GPU load, slower response.
                </span>
              </div>
              <div className="field">
                <label>Tracker</label>
                <select>
                  <option value="bytetrack">ByteTrack - Recommended</option>
                  <option value="deepsort">DeepSORT</option>
                  <option value="kalman">Kalman + IoU fallback</option>
                </select>
              </div>
              <div className="field">
                <label>Enable Modules</label>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: 8 }}>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.person !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, person: e.target.checked } })} /> Person
                  </label>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.vehicle !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, vehicle: e.target.checked } })} /> Vehicle
                  </label>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.bag !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, bag: e.target.checked } })} /> Bag/Object
                  </label>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.geofence !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, geofence: e.target.checked } })} /> Geofence
                  </label>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.anpr !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, anpr: e.target.checked } })} /> ANPR
                  </label>
                  <label className="checkbox-inline">
                    <input type="checkbox" checked={config.enabled_modules?.face !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, face: e.target.checked } })} /> Face
                  </label>
                </div>
              </div>
              <div className="field">
                <label>Event Cooldown (seconds)</label>
                <input
                  type="number"
                  min="0"
                  max="300"
                  value={config.event_cooldown_seconds || 30}
                  onChange={(e) => onConfigChange({ event_cooldown_seconds: parseInt(e.target.value) })}
                  className="range-input"
                />
                <span className="form-text small-text">
                  Minimum seconds between events for same track/zone.
                </span>
              </div>
              <div className="field">
                <label>Night Enhancement</label>
                <label className="checkbox-inline">
                  <input type="checkbox" checked={config.enabled_modules?.night_enhancement !== false} onChange={(e) => onConfigChange({ enabled_modules: { ...config.enabled_modules, night_enhancement: e.target.checked } })}/> Enable
                </label>
                <small className="form-text small-text">
                  Low-light detection with adjusted thresholds.
                </small>
              </div>
              <hr />
              <div className="field">
                <button 
                  className="btn-primary" 
                  onClick={startAnalytics}
                  disabled={inferRunning || !apiBaseUrl}
                >
                  {analyticsMode === "demo" ? "Start Demo Mode" : "Start Live Analytics"}
                </button>
                <button 
                  className="btn-secondary" 
                  onClick={stopAnalytics}
                  disabled={!analyticsRunning}
                >
                  Stop Analytics
                </button>
                <button 
                  className="btn-secondary" 
                  onClick={restartAnalytics}
                  disabled={!analyticsRunning}
                >
                  Restart
                </button>
              </div>
            </div>
          </div>

          <div className="panel-block">
            <div className="panel-title"><span>DETECTION METRICS</span></div>
            <div className="panel-body">
              <div className="metrics-grid">
                <div className="metric-card">
                  <div className="metric-label">SOURCE FPS</div>
                  <div className="metric-value" id="srcFps">{systemStats.fps?.toFixed(1) || '--'}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">PROCESSED FPS</div>
                  <div className="metric-value" id="procFps">{systemStats.processed_fps?.toFixed(1) ?? '--'}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">DETECTOR FPS</div>
                  <div className="metric-value" id="detFps">{systemStats.inference_ms ? (1000 / systemStats.inference_ms).toFixed(1) : '--'}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">INFERENCE MS</div>
                  <div className="metric-value" id="inferMs">{systemStats.inference_ms?.toFixed(1) ?? '--'}</div>
                </div>
              </div>
              <div className="metrics-grid">
                <div className="metric-card">
                  <div className="metric-label">TRACK COUNT</div>
                  <div className="metric-value" id="trackCount">{systemStats.tracks || 0}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">DETECTION COUNT</div>
                  <div className="metric-value" id="detCount">{systemStats.detections || 0}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">QUEUE DEPTH</div>
                  <div className="metric-value" id="queueDepth">{systemStats.queue_depth ?? 0}</div>
                </div>
                <div className="metric-card">
                  <div className="metric-label">DROPPED FRAMES</div>
                  <div className="metric-value" id="droppedFrames">{systemStats.dropped_frames ?? '--'}</div>
                </div>
              </div>
            </div>
          </div>
                  <button className="btn-secondary" onClick={() => setCameraModal({ open: true, editing: null })}>+ Add Camera</button>
                </>
              ) : (
                <div className="file-box" id="dropArea" onClick={() => fileInputRef.current?.click()}>
                  <input ref={fileInputRef} type="file" id="imageInput" accept="image/*" onChange={(e) => handleFile(e.target)} />
                  <div className="file-box-title" id="dropTitle">{imageFile ? imageFile.name : 'Mount Local Surveillance Frame'}</div>
                  <div className="file-box-sub" id="dropSub">
                    {imageFile ? `${(imageFile.size / (1024 * 1024)).toFixed(2)} MB${imageDims.w ? ` // ${imageDims.w}x${imageDims.h}px` : ''}` : 'PNG, JPEG, WebP, TIFF supported'}
                  </div>
                </div>
              )}

              <div className="field">
                <label>Sensor Spectrum Filter</label>
                <select id="spectrumSelect" value={spectrum} onChange={(e) => { setSpectrum(e.target.value); chirp('click'); }}>
                  {SPECTRUM_FILTERS.map((f) => (<option key={f.value} value={f.value}>{f.label}</option>))}
                </select>
              </div>
            </div>
          </div>

          <div className="panel-block">
            <div className="panel-title"><span>TARGET DETECTION QUERY</span></div>
            <div className="panel-body">
              <div className="field">
                <label>Target Query String</label>
                <input type="text" id="queryInput" className="input-text" value={query} onChange={(e) => {
                  setQuery(e.target.value);
                  onConfigChange({ custom_prompt: e.target.value });
                }} placeholder="e.g. person, backpack, vehicle, plate" />
              </div>
              <div className="field">
                <label>Tactical Quick-Presets</label>
                <div className="presets-row">
                  <button className="btn-chip" onClick={() => { setQuery('person, pedestrian'); onConfigChange({ custom_prompt: 'person, pedestrian' }); chirp('click'); }}>Personnel</button>
                  <button className="btn-chip" onClick={() => { setQuery('car, truck, suv, van'); onConfigChange({ custom_prompt: 'car, truck, suv, van' }); chirp('click'); }}>Vehicles</button>
                  <button className="btn-chip" onClick={() => { setQuery('backpack, bag, luggage'); onConfigChange({ custom_prompt: 'backpack, bag, luggage' }); chirp('click'); }}>Packages</button>
                </div>
              </div>
              <div className="field" style={{ marginTop: 10 }}>
                <label>Watchlist Operations</label>
                <div className="presets-row" style={{ gridTemplateColumns: '1fr' }}>
                  <button className="btn-secondary" onClick={() => { document.getElementById('watchlistImport').click(); chirp('click'); }}>Import detection profiles (.json)</button>
                  <input type="file" id="watchlistImport" style={{ display: 'none' }} accept=".json" multiple onChange={importProfiles} />
                </div>
              </div>
              <div className="field">
                <label><span>Target Confidence Gate</span><span className="field-mono-val" id="confDisplay">{confGate.toFixed(2)}</span></label>
                <input type="range" id="confSlider" min="0.05" max="0.95" step="0.05" value={confGate} onChange={(e) => setConfGate(parseFloat(e.target.value))} />
              </div>
              <div className="field">
                <label>Inference Mode (Live + Still)</label>
                <select value={config.inference_mode} onChange={(e) => onConfigChange({ inference_mode: e.target.value })}>
                  <option value="fast">Fast (MTP Only)</option>
                  <option value="hybrid">Hybrid (Recommended)</option>
                  <option value="slow">Slow (Auto-regressive)</option>
                </select>
              </div>
              <div className="field">
                <label>Detection Box Style</label>
                <select value={config.detection_style || 'standard'} onChange={(e) => onConfigChange({ detection_style: e.target.value })}>
                  <option value="standard">Standard (Rectangle)</option>
                  <option value="cube">3D Cube</option>
                  <option value="highlight">Highlight Overlay</option>
                  <option value="blinking">Blinking Box</option>
                  <option value="skeleton">Skeleton / Crosshair</option>
                </select>
              </div>
              <button id="runBtn" className="btn-primary" onClick={executeInference} disabled={sourceMode !== 'image' || runDisabled}>
                {inferRunning ? 'Running Detection...' : 'Run Zero-Shot Detection'}
              </button>
              {sourceMode === 'image' && (
                <button className="btn-secondary" onClick={handleDeduplicate} disabled={!detections || inferRunning}>
                  Deduplicate Detections
                </button>
              )}
              {sourceMode === 'live' && (
                <div style={{ fontSize: 10, color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  Live detections run server-side from AI Controls prompts below.
                </div>
              )}
            </div>
          </div>

          <div className="panel-block">
            <div className="panel-title"><span>AI CONTROLS</span><span className={cn('badge', systemStats.inference_available ? 'badge-green' : 'badge-amber')}>{systemStats.inference_available ? 'MODEL READY' : 'MODEL OFFLINE'}</span></div>
            <div className="panel-body">
              {AVAILABLE_PROMPTS.map((p) => (
                <SentinelToggle key={p.key} checked={!!config.prompts[p.key]} onChange={(v) => onConfigChange({ prompts: { [p.key]: v } })} label={p.label} />
              ))}
              <div className="field">
                <label><span>Global Confidence</span><span className="field-mono-val">{Number(config.confidence_threshold).toFixed(2)}</span></label>
                <input type="range" min="0.1" max="0.9" step="0.05" value={config.confidence_threshold} onChange={(e) => onConfigChange({ confidence_threshold: parseFloat(e.target.value) })} />
              </div>
              <SentinelToggle checked={!!config.tracking_enabled} onChange={(v) => onConfigChange({ tracking_enabled: v })} label="Object Tracking" />
            </div>
          </div>

          <div className="panel-block">
            <div className="panel-title"><span>VIRTUAL PERIMETER & TRIPWIRES</span></div>
            <div className="panel-body">
              <div style={{ fontSize: 11, color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }} id="geofenceStatus">
                Geo Points: {config.geofence?.length || 0} // Tripwires: {config.tripwires?.length || 0} {isDrawing ? '// DRAWING GEO' : ''}
              </div>
              <div className="btn-group" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
                <button className="btn-secondary" onClick={() => { setIsDrawing((d) => !d); chirp('click'); }}>{isDrawing ? 'Finish GEO' : 'Geofence'}</button>
                <button className="btn-secondary" id="drawTripwireBtn" onClick={() => { setWireStart(null); setIsDrawing('wire'); setSystemLog('Click two points on the live image to draw a tripwire'); chirp('click'); }}>Tripwire</button>
                <button className="btn-secondary" onClick={() => { onConfigChange({ geofence: [], tripwires: [] }); setIsDrawing(false); chirp('click'); }}>Clear All</button>
              </div>
            </div>
          </div>

          <div className="panel-block">
            <div className="panel-title"><span>TELEMETRY ACTIONS</span></div>
            <div className="panel-body">
              <div className="btn-group">
                <button className="btn-secondary" disabled={!detections} onClick={exportManifestJSON}>JSON Data</button>
                <button className="btn-secondary" disabled={!detections} onClick={exportManifestCSV}>CSV Data</button>
                <button className="btn-secondary" disabled={sourceMode === 'image' ? !imageURL : !frame} onClick={sourceMode === 'image' ? captureSnapshot : snapshotLive}>Snap Frame</button>
              </div>
              <div className="btn-group">
                <button className="btn-secondary" onClick={resetCanvasView}>Reset Zoom</button>
                <button className="btn-secondary" onClick={toggleMute} id="muteBtn">Audio: {isMuted ? 'MUTED' : 'ON'}</button>
                <button className="btn-secondary" onClick={clearDetections}>Purge</button>
              </div>
              <div className="btn-group" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}>
                <button className="btn-secondary" onClick={exportAlerts}>Export Alerts</button>
                <button className="btn-secondary" onClick={() => setSettingsModal(true)}>System Config</button>
              </div>
            </div>
          </div>
        </aside>

        {/* ============ CENTER: viewport ============ */}
        <main className="viewport-container" id="viewportContainer">
          <div className="viewport-hud">
            <div className="hud-top-bar">
              <span className="hud-pill" id="hudRes">Resolution: <b>{sourceMode === 'image' ? (imageDims.w ? `${imageDims.w} x ${imageDims.h}` : '-- x --') : (activeCamera?.name || 'LIVE FEED')}</b></span>
              <span className="hud-pill" id="hudZoom">Zoom: <b>{zoom.toFixed(2)}x</b></span>
              <span className="hud-pill" id="hudCount">Signatures: <b>{sourceMode === 'image' ? `${filteredBoxes.length} Locked` : `${systemStats.detections || 0} Det / ${systemStats.tracks || 0} Trk`}</b></span>
              {sourceMode === 'image' && detections?.dedupedCount !== undefined && (
                <span className="hud-pill" id="hudDedup">Dedup: <b>{detections.dedupedCount}</b></span>
              )}
            </div>
            <div className="hud-bottom-bar">
              <span className="hud-pill" id="hudTime">Latency: <b>{sourceMode === 'image' ? `${detections?.latency_ms ?? 0} ms` : `${systemStats.inference_ms || systemStats.avg_inference_ms || 0} ms`}</b></span>
              <span className="hud-pill">Coordinates: <b>Normalized [0-1000]</b></span>
              <span className="hud-pill" id="hudState">{sourceMode === 'image' ? hudState : connectionState.toUpperCase()}</span>
            </div>
          </div>

          <div className="viewport-tools">
            <button className="tool-btn" onClick={() => stepZoom(1.2)} title="Zoom In">+</button>
            <button className="tool-btn" onClick={() => stepZoom(0.8)} title="Zoom Out">-</button>
            <button className="tool-btn" onClick={resetCanvasView} title="Fit to Screen">&#10227;</button>
          </div>

          <div
            className="viewport-canvas-host"
            id="canvasHost"
            ref={canvasHostRef}
            onWheel={sourceMode === 'image' ? onWheel : undefined}
            onMouseDown={sourceMode === 'image' ? onMouseDown : undefined}
            onDoubleClick={sourceMode === 'image' ? resetCanvasView : undefined}
          >
            {sourceMode === 'image' ? (
              <>
                <img ref={sourceImgRef} id="sourceImage" src={imageURL || undefined} style={{ display: imageURL ? 'none' : undefined, maxWidth: imageURL ? undefined : 0 }} onLoad={onSourceImgLoad} alt="" />
                {!imageURL && <div className="crop-placeholder">Mount a surveillance frame from OPTICAL SOURCE panel to begin recon</div>}
                {imageURL && <canvas ref={mainCanvasRef} id="mainCanvas" className={spectrum} />}
              </>
            ) : (
              <div style={{ position: 'relative', width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                {frame ? (
                  <>
                    <img ref={liveImgRef} src={frame} alt="Live Stream" className={spectrum} style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain', opacity: isDrawing ? 0.7 : 1 }} onLoad={() => setLiveImgReady(true)} />
                    <canvas ref={geoCanvasRef} onClick={onLiveOverlayClick} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', cursor: isDrawing ? 'crosshair' : 'default' }} />
                    {!systemStats.inference_available && (
                      <div style={{ position: 'absolute', bottom: 52, left: 12, maxWidth: 340, border: '1px solid rgba(245,184,0,0.4)', background: 'rgba(0,0,0,0.75)', padding: '6px 10px', fontSize: 11, color: '#f5b800' }}>
                        Live video connected. Start a detector in Local models to enable detection.
                      </div>
                    )}
                  </>
                ) : (
                  <div className="crop-placeholder">Connecting to video stream...<br />{activeCamera?.name || 'No camera selected'}</div>
                )}
              </div>
            )}
          </div>
        </main>

        {/* ============ RIGHT: inspector + manifest + alerts ============ */}
        <aside className="sidebar right" aria-label="Analysis">
          <div className="panel-block">
            <div className="panel-title"><span>ISOLATED TARGET INSPECTOR</span></div>
            <div className="panel-body">
              <div className="target-crop-box" id="cropBox">
                <canvas ref={cropCanvasRef} id="cropCanvas" style={{ display: targetMetrics ? undefined : 'none' }} />
                {!targetMetrics && <div className="crop-placeholder" id="cropEmpty">Select an item from the manifest to inspect target crop</div>}
              </div>
              <div style={{ display: 'flex', gap: 6, marginTop: 10 }}>
                <button className="btn-secondary" style={{ flex: 1, fontSize: 11 }} disabled={!targetMetrics} onClick={() => { const link = document.createElement('a'); link.href = cropCanvasRef.current.toDataURL(); link.download = 'target-crop.png'; link.click(); }}>Export</button>
                <button className="btn-secondary" style={{ flex: 1, fontSize: 11 }} disabled={!targetMetrics} onClick={() => setCropPreview(cropCanvasRef.current.toDataURL())}>Pop Up</button>
                <button className="btn-secondary" style={{ flex: 1, fontSize: 11 }} disabled={!targetMetrics} onClick={() => cropCanvasRef.current.requestFullscreen().catch(e => setSystemLog(e.message))}>Full Screen</button>
              </div>
              <div className="metrics-grid" style={{ marginTop: 10 }}>
                <div className="metric-card"><div className="metric-label">BOUNDING RECT</div><div className="metric-value" id="targDims">{targetMetrics?.dims || '-- x --'}</div></div>
                <div className="metric-card"><div className="metric-label">EST. DISTANCE</div><div className="metric-value" id="targDist">{targetMetrics?.dist || '-- m'}</div></div>
                <div className="metric-card"><div className="metric-label">FRAME OCCUPANCY</div><div className="metric-value" id="targArea">{targetMetrics?.area || '-- %'}</div></div>
                <div className="metric-card"><div className="metric-label">THREAT MATRIX</div><div className="metric-value" id="targThreat">{targetMetrics?.threat || '--'}</div></div>
              </div>
              <div className="metrics-grid">
                <div className="metric-card"><div className="metric-label">CAM FPS</div><div className="metric-value">{Number(systemStats.fps || 0).toFixed(1)}</div></div>
                <div className="metric-card"><div className="metric-label">FRAMES</div><div className="metric-value">{Number(systemStats.frames_processed || 0).toLocaleString()}</div></div>
                <div className="metric-card"><div className="metric-label">DETECTIONS</div><div className="metric-value">{Number(systemStats.total_detections || 0).toLocaleString()}</div></div>
                <div className="metric-card"><div className="metric-label">ALERTS</div><div className="metric-value">{alerts.length}</div></div>
              </div>
            </div>
          </div>

          <div className="panel-block" style={{ flex: 1 }}>
            <div className="panel-title"><span>DETECTED SIGNATURES</span><span id="manifestTotalCount" style={{ fontFamily: 'var(--font-mono)' }}>{filteredBoxes.length} items</span></div>
            <div className="panel-body" style={{ padding: 10 }}>
              <div className="table-wrap">
                <table className="manifest-table">
                  <thead>
                    <tr><th>#</th><th>Target Class</th><th>Coords [X1, Y1, X2, Y2]</th><th>Level</th></tr>
                  </thead>
                  <tbody id="manifestTableBody">
                    {filteredBoxes.length === 0 ? (
                      <tr><td colSpan="4" style={{ textAlign: 'center', padding: 20, color: 'var(--text-dim)' }}>{detections ? 'No targets match current filters' : 'No target signatures logged'}</td></tr>
                    ) : (
                      filteredBoxes.map((b) => {
                        const origIdx = detections.boxes.indexOf(b);
                        const areaPct = (((b.x2 - b.x1) * (b.y2 - b.y1)) / 10000);
                        const t = threatOf(areaPct);
                        return (
                          <tr key={origIdx} id={`row-${origIdx}`} className={origIdx === selectedIndex ? 'active-row' : ''} onClick={() => focusTarget(origIdx)}>
                            <td style={{ fontWeight: 600, color: 'var(--text-white)' }}>{origIdx + 1}</td>
                            <td>{detections.query}</td>
                            <td>[{b.x1}, {b.y1}, {b.x2}, {b.y2}]</td>
                            <td><span className={cn('tag-threat', t.cls)}>{t.label}</span></td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="panel-block" style={{ flex: 1 }}>
            <div className="panel-title">
              <span>INCIDENT LOG</span>
              <span style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                <input type="text" className="input-text" style={{ width: 140, fontSize: 10, padding: '3px 6px' }} placeholder="Forensic search..." value={search} onChange={e => setSearch(e.target.value)} onKeyDown={e => { if (e.key === "Enter") setAlertQuery(search); }} />
                <button className="btn-secondary" style={{ padding: '3px 6px', fontSize: 10 }} onClick={() => setAlertQuery(search)}>Search</button>
                <span style={{ fontFamily: 'var(--font-mono)' }}>{alerts.length}</span>
                <select value={alertFilter} onChange={(e) => setAlertFilter(e.target.value)} style={{ width: 'auto', padding: '3px 6px', fontSize: 10 }}>
                  {['ALL', 'CRITICAL', 'WARNING', 'INFO', 'SUCCESS'].map((f) => (<option key={f} value={f}>{f}</option>))}
                </select>
              </span>
            </div>
            <div className="panel-body" style={{ padding: 10 }}>
              <div className="table-wrap" style={{ maxHeight: 300 }}>
                <table className="manifest-table">
                  <thead><tr><th>Time</th><th>Severity</th><th>Event</th><th></th></tr></thead>
                  <tbody>
                    {visibleAlerts.length === 0 ? (
                      <tr><td colSpan="4" style={{ textAlign: 'center', padding: 20, color: 'var(--text-dim)' }}>No events recorded</td></tr>
                    ) : (
                      visibleAlerts.slice(0, 100).map((a, i) => (
                        <tr key={i}>
                          <td>{new Date((a.timestamp || Date.now() / 1000) * 1000).toLocaleTimeString()}</td>
                          <td><span className={cn('tag-threat', a.severity === 'CRITICAL' ? 'threat-high' : a.severity === 'WARNING' ? 'threat-med' : 'threat-low')}>{a.severity}</span></td>
                          <td>{a.message || a.type}</td>
                          <td><button className="btn-secondary" style={{ width: 'auto', padding: '2px 7px' }} onClick={() => handleDismissAlert(a)} aria-label="Dismiss">X</button></td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
          <div className="panel-block" style={{ flex: 1 }}>
            <div className="panel-title">
              <span>SITUATIONAL AWARENESS (GIS)</span>
            </div>
            <div className="panel-body" style={{ padding: 0, position: 'relative' }}>
              <div style={{ height: 250, width: '100%', background: '#222' }}>
                <MapContainer center={[38.8977, -77.0365]} zoom={15} style={{ height: '100%', width: '100%' }}>
                  <TileLayer
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    attribution="&copy; OpenStreetMap contributors"
                  />
                  <Marker position={[38.8977, -77.0365]}>
                    <Popup>Prototype map reference point</Popup>
                  </Marker>
                </MapContainer>
              </div>
            </div>
          </div>
        </aside>
      </div>

      <footer>
        <div className="footer-log" id="systemLog">{systemLog}</div>
        <div>SENTINEL-3B C2 VLM ENGINE</div>
      </footer>

      <CameraModal
        isOpen={cameraModal.open}
        onClose={() => setCameraModal({ open: false, editing: null })}
        onSave={handleSaveCamera}
        editingCamera={cameraModal.editing} api={apiBaseUrl}
      />
      <SettingsModal
        isOpen={settingsModal}
        onClose={() => setSettingsModal(false)}
        config={config}
        onConfigChange={onConfigChange}
      />
      <style>{`
        .sentinel-toggle { display: flex; align-items: center; gap: 10px; cursor: pointer; padding: 2px 0; }
        .sentinel-toggle-disabled { opacity: 0.55; cursor: not-allowed; }
        .sentinel-toggle-track { width: 30px; min-width: 30px; height: 17px; border-radius: 999px; background: #d6dee7; border: 1px solid #c2ccd7; position: relative; transition: background 0.15s ease; }
        .sentinel-toggle-on { background: var(--intel-blue); border-color: #0d4fd5; }
        .sentinel-toggle-thumb { position: absolute; top: 1px; left: 1px; width: 13px; height: 13px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(16,24,40,0.25); transition: left 0.15s ease; }
        .sentinel-toggle-on .sentinel-toggle-thumb { left: 14px; }
        .sentinel-toggle-label { font-size: 12px; color: var(--text-primary); }
        .sentinel-modal-overlay { position: fixed; inset: 0; background: rgba(16,24,40,0.45); display: flex; align-items: center; justify-content: center; z-index: 200; padding: 16px; }
        .sentinel-modal { width: 520px; max-width: 100%; max-height: 90vh; overflow-y: auto; background: #fff; border: 1px solid var(--border); border-radius: 7px; box-shadow: var(--shadow-md); }
      `}</style>
    </>
  );
}

/* ================= Modals ================= */
function CameraModal({ isOpen, onClose, onSave, editingCamera, api }) {
  const [form, setForm] = useState({ sourceType: 'webcam', source: '', name: '', camera_id: '', username: '', password: '', fps_target: 30, width: '', height: '' });

  useEffect(() => {
    if (editingCamera) {
      setForm({
        sourceType: editingCamera.source_type === 'rtsp' ? 'rtsp' : editingCamera.source_type === 'http_mjpeg' ? 'http' : editingCamera.source_type === 'file' ? 'file' : 'webcam',
        source: editingCamera.source ?? '',
        name: editingCamera.name ?? '',
        camera_id: editingCamera.id ?? '',
        username: editingCamera.username || '',
        password: editingCamera.password || '',
        fps_target: editingCamera.fps_target ?? 30,
        width: editingCamera.resolution?.[0] || '',
        height: editingCamera.resolution?.[1] || '',
      });
    } else {
      setForm({ sourceType: 'webcam', source: '', name: '', camera_id: '', username: '', password: '', fps_target: 30, width: '', height: '' });
    }
  }, [editingCamera, isOpen]);

  const [scanMessage, setScanMessage] = useState('');
  const scan = async () => {
    setScanMessage('Scanning…');
    try {
      const r = await fetch(api + '/api/cameras/scan', {headers: {Authorization: 'Bearer admin_secret'}});
      if (!r.ok) throw Error(r.statusText);
      const devices = (await r.json()).available_cameras;
      setScanMessage(devices.map(d => d.id + ' (' + d.status + ')').join(', ') || 'No cameras found');
      const device = devices.find(d => d.status === 'available') || devices[0];
      if (device) setForm(f => ({...f, sourceType: 'webcam', source: device.id}));
    } catch (e) { setScanMessage(e.message); }
  };
  const submit = () => {
    onSave({ ...form, resolution: form.width && form.height ? [Number(form.width), Number(form.height)] : undefined });
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={editingCamera ? 'Edit Camera' : 'Add Camera'}
      footer={<div className="btn-group" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}><button className="btn-secondary" onClick={onClose}>Cancel</button><button className="btn-primary" onClick={submit}>{editingCamera ? 'Save Changes' : 'Add Camera'}</button></div>}>
      <div className="field">
        <label>Source Type</label>
        <select value={form.sourceType} onChange={(e) => setForm({ ...form, sourceType: e.target.value })}>
          <option value="webcam">Webcam (index)</option>
          <option value="rtsp">RTSP Stream</option>
          <option value="http">HTTP/MJPEG</option>
          <option value="file">Video File</option>
        </select>
      </div>
      <div className="field">
        <label>Source (URL or Index)</label>
        <div style={{ display: 'flex', gap: 6 }}>
          <input className="input-text" style={{ flex: 1 }} value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} placeholder={form.sourceType === 'webcam' ? '0' : 'rtsp://...'} />
          <button className="btn-secondary" style={{ width: 'auto', padding: '4px 8px', fontSize: 10 }} onClick={scan}>Scan Local</button><output>{scanMessage}</output>
        </div>
      </div>
      <div className="field"><label>Camera ID</label><input className="input-text" value={form.camera_id} onChange={(e) => setForm({ ...form, camera_id: e.target.value })} placeholder="Auto-generated if empty" /></div>
      <div className="field"><label>Display Name</label><input className="input-text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="BOP-ALPHA-CAM-01" /></div>
      <div className="field"><label>FPS Target</label><input className="input-text" type="number" value={form.fps_target} onChange={(e) => setForm({ ...form, fps_target: e.target.value })} /></div>
    </Modal>
  );
}

function SettingsModal({ isOpen, onClose, config, onConfigChange }) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title="System Settings"
      footer={<button className="btn-secondary" onClick={onClose}>Close</button>}>
      <div className="field">
        <label>Model Configuration</label>
        <select value={config.inference_mode} onChange={(e) => onConfigChange({ inference_mode: e.target.value })}>
          <option value="fast">Fast - MTP Only (Lowest Latency)</option>
          <option value="hybrid">Hybrid - Balanced (Recommended)</option>
          <option value="slow">Slow - Auto-regressive (Highest Accuracy)</option>
        </select>
      </div>
      <div className="field">
        <label><span>Global Confidence</span><span className="field-mono-val">{Number(config.confidence_threshold).toFixed(2)}</span></label>
        <input type="range" min="0.1" max="0.9" step="0.05" value={config.confidence_threshold} onChange={(e) => onConfigChange({ confidence_threshold: parseFloat(e.target.value) })} />
      </div>
      <div className="field">
        <label>Webhook Integration (Alerts)</label>
        <input className="input-text" placeholder="https://..." value={(config.webhooks || []).join(", ")} onChange={e => onConfigChange({webhooks: e.target.value.split(",").map(s => s.trim())})} />
      </div>
      <SentinelToggle checked={!!config.tracking_enabled} onChange={(v) => onConfigChange({ tracking_enabled: v })} label="Enable Multi-Object Tracking" />
    </Modal>
  );
}
