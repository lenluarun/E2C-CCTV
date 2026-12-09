import React, {useEffect, useState} from 'react';

export function Modal({ isOpen, onClose, title, children, footer }) {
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

export function CameraModal({ isOpen, onClose, onSave, editingCamera, browseFile }) {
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
          {browseFile && form.sourceType === 'file' && <button className="btn-secondary" onClick={async () => {
            const path = await browseFile();
            if (path) setForm(prev => ({...prev, source:path}));
          }}>Browse…</button>}
        </div>
      </div>
      <div className="field"><label>Camera ID</label><input className="input-text" value={form.camera_id} onChange={(e) => setForm({ ...form, camera_id: e.target.value })} placeholder="Auto-generated if empty" /></div>
      <div className="field"><label>Display Name</label><input className="input-text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="BOP-ALPHA-CAM-01" /></div>
      <div className="field"><label>FPS Target</label><input className="input-text" type="number" value={form.fps_target} onChange={(e) => setForm({ ...form, fps_target: e.target.value })} /></div>
    </Modal>
  );
}

export function ZoomControls({stepZoom, resetCanvasView}) {
return (
<div className="viewport-tools">
            <button className="tool-btn" onClick={() => stepZoom(1.2)} title="Zoom In">+</button>
            <button className="tool-btn" onClick={() => stepZoom(0.8)} title="Zoom Out">-</button>
            <button className="tool-btn" onClick={resetCanvasView} title="Fit to Screen">&#10227;</button>
          </div>
);
}
export function CameraRegistry({cameras, activeCameraId, handleCameraSelect, setCameraModal, handleRemoveCamera}) {
return (<>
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
</>);
}
export function DashboardHeader({children, title="CCTV-Survillence RECON & SURVEILLANCE SUITE", badge="PRO-VLM 3B", logo="/assets/logo.png"}) {
return <header>
        <div className="nav-brand" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <img src={logo} alt="Logo" style={{ height: 30, objectFit: 'contain' }} />
          <span className="brand-badge">{badge}</span>
          <span className="brand-title">{title}</span>
        </div>
{children}</header>;
}
