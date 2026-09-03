import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';

// ============================================================================
// UTILITY COMPONENTS
// ============================================================================

const cn = (...classes) => classes.filter(Boolean).join(' ');

function Tooltip({ children, content, position = 'top' }) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative inline-flex" onMouseEnter={() => setVisible(true)} onMouseLeave={() => setVisible(false)}>
      {children}
      <div className={cn('tooltip', position === 'top' && 'bottom-full left-1/2 -translate-x-1/2 mb-2', position === 'bottom' && 'top-full left-1/2 -translate-x-1/2 mt-2', visible && 'show')}>
        {content}
      </div>
    </div>
  );
}

function Badge({ children, variant = 'primary', className }) {
  return (
    <span className={cn('badge', `badge-${variant}`, className)}>
      {children}
    </span>
  );
}

function Button({ children, variant = 'secondary', size, className, onClick, disabled, icon, ...props }) {
  return (
    <button
      className={cn('btn', `btn-${variant}`, size && `btn-${size}`, className, disabled && 'opacity-50 cursor-not-allowed')}
      onClick={onClick}
      disabled={disabled}
      {...props}
    >
      {icon && <span className="flex items-center">{icon}</span>}
      {children}
    </button>
  );
}

function Toggle({ checked, onChange, label, className, disabled }) {
  return (
    <label className={cn('flex items-center gap-3 cursor-pointer', disabled && 'opacity-50 cursor-not-allowed', className)}>
      <div
        className={cn('toggle', checked && 'toggle-checked')}
        onClick={() => !disabled && onChange(!checked)}
        onKeyDown={(e) => {
          if (!disabled && (e.key === 'Enter' || e.key === ' ')) {
            e.preventDefault();
            onChange(!checked);
          }
        }}
        role="switch"
        aria-checked={checked}
        aria-label={label}
        tabIndex={disabled ? -1 : 0}
      >
        <input type="checkbox" checked={checked} onChange={() => {}} onClick={(e) => e.stopPropagation()} disabled={disabled} tabIndex={-1} aria-hidden="true" />
        <span className="toggle-track" />
        <span className="toggle-thumb" />
      </div>
      {label && <span className="text-sm text-text-secondary">{label}</span>}
    </label>
  );
}

function Input({ label, value, onChange, placeholder, type = 'text', className, icon, ...props }) {
  return (
    <div className="flex flex-col gap-1">
      {label && <label className="text-xs text-text-muted uppercase tracking-wider">{label}</label>}
      <div className="relative">
        {icon && <div className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted">{icon}</div>}
        <input
          type={type}
          className={cn('input', icon && 'pl-9', className)}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          {...props}
        />
      </div>
    </div>
  );
}

function Select({ label, value, onChange, options, className, placeholder }) {
  return (
    <div className="flex flex-col gap-1">
      {label && <label className="text-xs text-text-muted uppercase tracking-wider">{label}</label>}
      <select
        className={cn('select', className)}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {placeholder && <option value="" disabled>{placeholder}</option>}
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>{opt.label}</option>
        ))}
      </select>
    </div>
  );
}

function MetricCard({ label, value, trend, trendLabel, icon, className }) {
  return (
    <div className={cn('metric-card', className)}>
      <div className="flex items-start justify-between">
        <div>
          <div className="metric-label">{label}</div>
          <div className="metric-value">{value}</div>
          {trend !== undefined && (
            <div className={cn('metric-trend', trend >= 0 ? 'metric-trend-up' : 'metric-trend-down')}>
              {trend >= 0 ? '▲' : '▼'} {Math.abs(trend)}% {trendLabel || 'vs last period'}
            </div>
          )}
        </div>
        {icon && <div className="text-text-muted/50">{icon}</div>}
      </div>
    </div>
  );
}

function AlertCard({ alert, onDismiss }) {
  const severityClasses = {
    CRITICAL: 'alert-critical',
    WARNING: 'alert-warning',
    INFO: 'alert-info',
    SUCCESS: 'alert-success'
  };

  const timeAgo = useMemo(() => {
    const diff = Date.now() - (alert.timestamp * 1000);
    if (diff < 60000) return `${Math.floor(diff / 1000)}s ago`;
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    return `${Math.floor(diff / 3600000)}h ago`;
  }, [alert.timestamp]);

  return (
    <div className={cn(severityClasses[alert.severity] || 'alert-info', 'animate-in')}>
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono text-text-muted">{timeAgo}</span>
            <Badge variant={alert.severity === 'CRITICAL' ? 'danger' : alert.severity === 'WARNING' ? 'warning' : alert.severity === 'INFO' ? 'info' : 'success'}>
              {alert.type}
            </Badge>
          </div>
          <p className="text-sm text-text-primary">{alert.message}</p>
          {alert.metadata && (
            <div className="mt-1 text-[11px] text-text-muted font-mono">
              {Object.entries(alert.metadata).map(([k, v]) => (
                <span key={k} className="mr-2">{k}: {v}</span>
              ))}
            </div>
          )}
        </div>
        {onDismiss && (
          <button
            className="btn-ghost btn-sm p-1 text-text-muted hover:text-danger"
            onClick={() => onDismiss(alert)}
            aria-label="Dismiss alert"
          >
            ✕
          </button>
        )}
      </div>
    </div>
  );
}

function Modal({ isOpen, onClose, title, children, footer }) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay animate-in" onClick={onClose}>
      <div className="modal animate-in" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3 className="font-semibold text-sm">{title}</h3>
          <button className="btn-ghost btn-icon" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-footer">{footer}</div>}
      </div>
    </div>
  );
}

function Dropdown({ trigger, items, align = 'right' }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    function handleClickOutside(e) {
      if (ref.current && !ref.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div className="relative" ref={ref}>
      <div onClick={() => setOpen(!open)}>{trigger}</div>
      {open && (
        <div className={cn('dropdown', align === 'right' && 'right-0', align === 'left' && 'left-0')} role="menu">
          {items.map((item, i) => (
            <div
              key={i}
              className={cn('dropdown-item', item.divider && 'dropdown-divider', item.disabled && 'opacity-50 cursor-not-allowed')}
              onClick={() => !item.disabled && (item.onClick?.(), setOpen(false))}
              role="menuitem"
            >
              {item.divider ? null : item.label}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Tabs({ tabs, activeTab, onChange, className }) {
  return (
    <div className={cn('tab-nav', className)} role="tablist">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          className={cn('tab-btn', activeTab === tab.id && 'tab-btn-active')}
          onClick={() => onChange(tab.id)}
          role="tab"
          aria-selected={activeTab === tab.id}
        >
          {tab.icon && <span className="mr-1">{tab.icon}</span>}
          {tab.label}
        </button>
      ))}
    </div>
  );
}

function Spinner({ size = 20, className }) {
  return <div className={cn('spinner', `w-${size/4} h-${size/4}`, className)} />;
}

// ============================================================================
// MAIN APP COMPONENTS
// ============================================================================

function Header({ stats, onCameraSelect, cameras, time, connectionState, onOpenSettings, onExportAlerts, onSnapshot }) {
  return (
    <header className="h-12 bg-bg-secondary border-b border-border-primary flex items-center justify-between px-4 shadow-lg z-20 glass-strong">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-md flex items-center justify-center" style={{ background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-tertiary))' }}>
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </div>
          <span className="font-bold text-text-primary tracking-wider text-sm">IBVAP</span>
          <span className="text-[10px] text-text-muted uppercase">v1.0.0</span>
        </div>

        <div className="hidden md:flex items-center gap-1">
          <Dropdown
            trigger={<Button variant="ghost" size="sm" icon={<svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6h16M4 12h16M4 18h16" /></svg>}>Cameras</Button>}
            items={cameras.map(c => ({
              label: <div className="flex items-center gap-2"><span className={cn('status-dot', c.healthy ? 'status-online' : 'status-offline')} />{c.name} <span className="text-[10px] text-text-muted">({c.fps.toFixed(1)} FPS)</span></div>,
              onClick: () => onCameraSelect(c.id),
              disabled: !c.enabled
            }))}
          />
          <Dropdown
            trigger={<Button variant="ghost" size="sm">Views</Button>}
            items={[
              { label: 'System Config', onClick: onOpenSettings },
              { divider: true },
              { label: 'Fullscreen', onClick: () => {
                 if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(()=>{});
                 else document.exitFullscreen().catch(()=>{});
              } }
            ]}
          />
          <Dropdown
            trigger={<Button variant="ghost" size="sm">Tools</Button>}
            items={[
              { label: 'Snapshot', onClick: onSnapshot },
              { label: 'Export Alerts', onClick: onExportAlerts },
              { divider: true },
              { label: 'Model Settings', onClick: onOpenSettings }
            ]}
          />
        </div>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden lg:flex items-center gap-4 text-[11px] font-mono">
          <div className="flex items-center gap-1">
            <span className="text-text-muted">CPU</span>
            <span className="text-success">{stats.cpu ?? 'N/A'}{stats.cpu != null && '%'}</span>
          </div>
          <div className="flex items-center gap-1 border-l border-border-primary pl-3">
            <span className="text-text-muted">GPU</span>
            <span className="text-warning">{stats.gpu ?? 'N/A'}{stats.gpu != null && '%'}</span>
          </div>
          <div className="flex items-center gap-1 border-l border-border-primary pl-3">
            <span className="text-text-muted">MEM</span>
            <span className="text-info">{stats.mem ?? 'N/A'}</span>
          </div>
          <div className="flex items-center gap-1 border-l border-border-primary pl-3">
            <span className="text-text-muted">FPS</span>
            <span className="text-accent-primary">{stats.fps}</span>
          </div>
        </div>

        <div className="flex items-center gap-2 border-l border-border-primary pl-4">
          <span className="text-[11px] font-mono text-text-secondary">{time}</span>
          <div className={cn('w-2 h-2 rounded-full', connectionState === 'connected' ? 'bg-success status-online' : 'bg-warning')} title={`Backend ${connectionState}`} />
        </div>
      </div>
    </header>
  );
}

function CameraSidebar({ cameras, activeCameraId, onSelect, onAdd, onEdit, onRemove }) {
  return (
    <aside className="camera-sidebar w-64 bg-bg-secondary border-r border-border-primary flex flex-col overflow-hidden">
      <div className="p-3 border-b border-border-primary flex items-center justify-between">
        <h3 className="ibvap-panel-title">Cameras</h3>
        <Button variant="ghost" size="sm" icon={<svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" /></svg>} onClick={onAdd} />
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {cameras.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-text-muted text-sm">
            <svg className="w-12 h-12 mb-3 opacity-30" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg>
            <p>No cameras configured</p>
            <Button variant="primary" size="sm" className="mt-3" onClick={onAdd}>Add Camera</Button>
          </div>
        ) : (
          <div className="space-y-1">
            {cameras.map((cam) => (
              <div
                key={cam.id}
                className={cn('camera-card', activeCameraId === cam.id && 'camera-card-active')}
                onClick={() => onSelect(cam.id)}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 flex-1 min-w-0">
                    <span className={cn('status-dot', cam.healthy ? 'status-online' : 'status-offline')} />
                    <div className="min-w-0">
                      <p className="text-sm font-medium truncate">{cam.name}</p>
                      <p className="text-[10px] text-text-muted truncate">{cam.source_type} • {cam.fps.toFixed(1)} FPS</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <Button variant="ghost" size="sm" icon={<svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" /></svg>} onClick={(e) => { e.stopPropagation(); onEdit(cam); }} />
                    <Button variant="ghost" size="sm" icon={<svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>} onClick={(e) => { e.stopPropagation(); onRemove(cam.id); }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
}

function ControlPanel({ config, onConfigChange, availablePrompts, inferenceAvailable }) {
  return (
    <aside className="control-panel w-72 bg-bg-secondary border-l border-border-primary flex flex-col overflow-hidden">
      <div className="p-3 border-b border-border-primary flex items-center justify-between">
        <h3 className="ibvap-panel-title">AI Controls</h3>
        <Badge variant={inferenceAvailable ? 'success' : 'warning'}>{inferenceAvailable ? 'MODEL READY' : 'MODEL OFFLINE'}</Badge>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {/* Detection Models */}
        <div>
          <h4 className="text-[10px] uppercase tracking-wider text-text-muted mb-3">Detection Models</h4>
          <div className="space-y-2">
            {availablePrompts.map((prompt) => (
              <Toggle
                key={prompt.key}
                checked={config.prompts[prompt.key]}
                onChange={(v) => onConfigChange({ prompts: { [prompt.key]: v } })}
                label={prompt.label}
                className="w-full"
              />
            ))}
          </div>
        </div>

        {/* Inference Settings */}
        <div className="border-t border-border-primary pt-4">
          <h4 className="text-[10px] uppercase tracking-wider text-text-muted mb-3">Inference Settings</h4>
          <div className="space-y-3">
            <Select
              label="Mode"
              value={config.inference_mode}
              onChange={(v) => onConfigChange({ inference_mode: v })}
              options={[
                { value: 'fast', label: 'Fast (MTP Only)' },
                { value: 'hybrid', label: 'Hybrid (Recommended)' },
                { value: 'slow', label: 'Slow (Auto-regressive)' }
              ]}
            />
            <Input
              label="Confidence Threshold"
              type="range"
              min="0.1"
              max="0.9"
              step="0.05"
              value={config.confidence_threshold}
              onChange={(v) => onConfigChange({ confidence_threshold: parseFloat(v) })}
              className="w-full"
            />
            <Toggle
              checked={config.tracking_enabled}
              onChange={(v) => onConfigChange({ tracking_enabled: v })}
              label="Object Tracking"
            />
          </div>
        </div>

        {/* Geofence */}
        <div className="border-t border-border-primary pt-4">
          <h4 className="text-[10px] uppercase tracking-wider text-text-muted mb-3">Virtual Perimeter</h4>
          <div className="space-y-2">
            <Toggle
              checked={config.geofence.length > 0}
              onChange={(v) => !v && onConfigChange({ geofence: [] })}
              label="Enable Geofence"
            />
            {config.geofence.length > 0 && (
              <div className="space-y-1">
                <p className="text-[11px] text-text-muted">Points: {config.geofence.length}</p>
                <Button variant="danger" size="sm" className="w-full" onClick={() => onConfigChange({ geofence: [] })}>Clear Geofence</Button>
              </div>
            )}
          </div>
        </div>

      </div>
    </aside>
  );
}

function VideoView({ frame, geofence, isDrawing, onCanvasClick, onDrawToggle, onClearGeofence, stats, cameraName }) {
  const canvasRef = useRef(null);
  const videoRef = useRef(null);
  const [imageReady, setImageReady] = useState(false);

  const handleOverlayClick = (event) => {
    if (!isDrawing || !videoRef.current?.naturalWidth) return;
    const canvas = canvasRef.current;
    const canvasRect = canvas.getBoundingClientRect();
    const imageRect = videoRef.current.getBoundingClientRect();
    const scale = Math.min(imageRect.width / videoRef.current.naturalWidth, imageRect.height / videoRef.current.naturalHeight);
    const imageWidth = videoRef.current.naturalWidth * scale;
    const imageHeight = videoRef.current.naturalHeight * scale;
    const offsetX = imageRect.left - canvasRect.left + (imageRect.width - imageWidth) / 2;
    const offsetY = imageRect.top - canvasRect.top + (imageRect.height - imageHeight) / 2;
    const x = (event.clientX - canvasRect.left - offsetX) / imageWidth;
    const y = (event.clientY - canvasRect.top - offsetY) / imageHeight;
    if (x >= 0 && x <= 1 && y >= 0 && y <= 1) onCanvasClick({ x, y });
  };

  // Draw geofence on canvas overlay
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (geofence.length > 0 && videoRef.current?.naturalWidth) {
      const imageRect = videoRef.current.getBoundingClientRect();
      const containerRect = canvas.getBoundingClientRect();
      const scale = Math.min(imageRect.width / videoRef.current.naturalWidth, imageRect.height / videoRef.current.naturalHeight);
      const imageWidth = videoRef.current.naturalWidth * scale;
      const imageHeight = videoRef.current.naturalHeight * scale;
      const offsetX = imageRect.left - containerRect.left + (imageRect.width - imageWidth) / 2;
      const offsetY = imageRect.top - containerRect.top + (imageRect.height - imageHeight) / 2;

      ctx.strokeStyle = 'rgba(239, 68, 68, 0.8)';
      ctx.fillStyle = 'rgba(239, 68, 68, 0.15)';
      ctx.lineWidth = 2;
      ctx.setLineDash(isDrawing ? [8, 4] : []);

      ctx.beginPath();
      geofence.forEach((p, i) => {
        const x = offsetX + p[0] * imageWidth;
        const y = offsetY + p[1] * imageHeight;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Draw points
      geofence.forEach((p) => {
        const x = offsetX + p[0] * imageWidth;
        const y = offsetY + p[1] * imageHeight;
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fillStyle = '#ef4444';
        ctx.fill();
        ctx.strokeStyle = '#fff';
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    }
  }, [geofence, isDrawing, imageReady]);

  return (
    <div className="video-container flex-1 relative">
      {frame ? (
        <>
          <img
            ref={videoRef}
            src={frame}
            alt="Live Stream"
            className="w-full h-full object-contain"
            onLoad={() => setImageReady(true)}
            style={{ opacity: isDrawing ? 0.7 : 1 }}
          />
          <canvas
            ref={canvasRef}
            className="geofence-canvas"
            onClick={handleOverlayClick}
            style={{ cursor: isDrawing ? 'crosshair' : 'default' }}
          />
          {!stats.inference_available && (
            <div className="absolute bottom-12 left-3 max-w-xs rounded border border-warning/40 bg-black/75 px-3 py-2 text-xs text-warning">
              Live video is connected. Detection is disabled because the real AI model is unavailable.
            </div>
          )}
        </>
      ) : (
        <div className="w-full h-full flex flex-col items-center justify-center text-text-muted">
          <Spinner size={48} className="mb-4" />
          <p>Connecting to video stream...</p>
          <p className="text-[11px] mt-2">{cameraName || 'No camera selected'}</p>
        </div>
      )}

      {/* Header Overlay */}
      <div className="absolute top-0 left-0 right-0 p-3 flex items-center justify-between pointer-events-none">
        <div className="pointer-events-auto flex items-center gap-3">
          <div className="flex items-center gap-2 bg-black/50 backdrop-blur px-3 py-1.5 rounded-lg border border-border-primary">
            <span className="status-dot status-online" />
            <span className="text-sm font-medium text-text-primary">{cameraName || 'No Camera'}</span>
          </div>
        </div>
        <div className="pointer-events-auto flex items-center gap-2">
          <Button
            variant={isDrawing ? 'primary' : 'secondary'}
            size="sm"
            onClick={onDrawToggle}
            className="whitespace-nowrap"
          >
            {isDrawing ? 'Finish Drawing' : 'Draw Geofence'}
          </Button>
          {geofence.length > 0 && (
            <Button variant="danger" size="sm" onClick={onClearGeofence}>Clear</Button>
          )}
        </div>
      </div>

      {/* Stats Overlay */}
      <div className="video-stats pointer-events-none">
        <span className="stat-badge">INF: {stats.inference_ms}ms</span>
        <span className="stat-badge">DET: {stats.detections}</span>
        <span className="stat-badge">TRK: {stats.tracks}</span>
        <span className="stat-badge">CAM: {stats.fps.toFixed(1)} FPS</span>
      </div>

      {/* Coordinates */}
      <div className="absolute bottom-2 left-3 text-[10px] font-mono text-text-secondary pointer-events-none">
        COORD: 28.5355°N, 77.3910°E | MODEL: LocateAnything-3B
      </div>
    </div>
  );
}

function AlertPanel({ alerts, onDismiss, filter, onFilterChange }) {
  const severityFilters = ['ALL', 'CRITICAL', 'WARNING', 'INFO', 'SUCCESS'];

  return (
    <aside className="alert-panel w-80 bg-bg-secondary border-l border-border-primary flex flex-col overflow-hidden">
      <div className="p-3 border-b border-border-primary flex items-center justify-between">
        <h3 className="ibvap-panel-title">Incident Log</h3>
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono bg-bg-tertiary px-2 py-0.5 rounded">{alerts.length}</span>
          <select
            className="select input-sm w-auto"
            value={filter}
            onChange={(e) => onFilterChange(e.target.value)}
          >
            {severityFilters.map(f => <option key={f} value={f}>{f}</option>)}
          </select>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {alerts.length === 0 ? (
          <div className="h-full flex items-center justify-center text-text-muted text-sm">
            No events recorded
          </div>
        ) : (
          alerts
            .filter(a => filter === 'ALL' || a.severity === filter)
            .map((alert, idx) => (
              <AlertCard key={idx} alert={alert} onDismiss={onDismiss} />
            ))
        )}
      </div>
    </aside>
  );
}

function CameraModal({ isOpen, onClose, onSave, editingCamera }) {
  const [form, setForm] = useState({
    sourceType: 'webcam',
    source: '',
    name: '',
    camera_id: '',
    username: '',
    password: '',
    fps_target: 30,
    width: '',
    height: ''
  });

  useEffect(() => {
    if (editingCamera) {
      setForm({
        sourceType: editingCamera.source_type === 'rtsp' ? 'rtsp' : editingCamera.source_type === 'http_mjpeg' ? 'http' : editingCamera.source_type === 'file' ? 'file' : 'webcam',
        source: editingCamera.source,
        name: editingCamera.name,
        camera_id: editingCamera.id,
        username: editingCamera.username || '',
        password: editingCamera.password || '',
        fps_target: editingCamera.fps_target,
        width: editingCamera.resolution?.[0] || '',
        height: editingCamera.resolution?.[1] || ''
      });
    } else {
      setForm({ sourceType: 'webcam', source: '', name: '', camera_id: '', username: '', password: '', fps_target: 30, width: '', height: '' });
    }
  }, [editingCamera, isOpen]);

  const handleSubmit = (e) => {
    e.preventDefault();
    onSave({ ...form, resolution: form.width && form.height ? [Number(form.width), Number(form.height)] : undefined });
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={editingCamera ? 'Edit Camera' : 'Add Camera'}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Select
          label="Source Type"
          value={form.source.startsWith('rtsp') ? 'rtsp' : form.source.startsWith('http') ? 'http' : isNaN(form.source) ? 'file' : 'webcam'}
          onChange={(v) => setForm({...form, sourceType: v})}
          options={[
            { value: 'webcam', label: 'Webcam (index)' },
            { value: 'rtsp', label: 'RTSP Stream' },
            { value: 'http', label: 'HTTP/MJPEG' },
            { value: 'file', label: 'Video File' }
          ]}
        />
        <Input
          label="Source (URL or Index)"
          value={form.source}
          onChange={(v) => setForm({...form, source: v})}
          placeholder={form.sourceType === 'webcam' ? '0' : form.sourceType === 'file' ? 'C:\\video.mp4' : 'rtsp://...'}
          type={form.sourceType === 'webcam' ? 'number' : 'text'}
        />
        <Input
          label="Camera ID"
          value={form.camera_id}
          onChange={(v) => setForm({...form, camera_id: v})}
          placeholder="Auto-generated if empty"
        />
        <Input
          label="Display Name"
          value={form.name}
          onChange={(v) => setForm({...form, name: v})}
          placeholder="BOP-ALPHA-CAM-01"
        />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Width" type="number" value={form.width} onChange={(v) => setForm({...form, width: v})} placeholder="1920" />
          <Input label="Height" type="number" value={form.height} onChange={(v) => setForm({...form, height: v})} placeholder="1080" />
        </div>
        <Input label="FPS Target" type="number" value={form.fps_target} onChange={(v) => setForm({...form, fps_target: parseInt(v)})} placeholder="30" />
        <div className="grid grid-cols-2 gap-3">
          <Input label="Username" value={form.username} onChange={(v) => setForm({...form, username: v})} placeholder="admin" />
          <Input label="Password" type="password" value={form.password} onChange={(v) => setForm({...form, password: v})} placeholder="••••••" />
        </div>
      </form>
      <div className="modal-footer">
        <Button variant="secondary" onClick={onClose}>Cancel</Button>
        <Button variant="primary" onClick={handleSubmit}>{editingCamera ? 'Save Changes' : 'Add Camera'}</Button>
      </div>
    </Modal>
  );
}

function SettingsModal({ isOpen, onClose, config, onConfigChange }) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title="System Settings">
      <div className="space-y-6">
        <div>
          <h4 className="text-xs uppercase tracking-wider text-text-muted mb-3">Model Configuration</h4>
          <Select
            label="Inference Mode"
            value={config.inference_mode}
            onChange={(v) => onConfigChange({ inference_mode: v })}
            options={[
              { value: 'fast', label: 'Fast - MTP Only (Lowest Latency)' },
              { value: 'hybrid', label: 'Hybrid - Balanced (Recommended)' },
              { value: 'slow', label: 'Slow - Auto-regressive (Highest Accuracy)' }
            ]}
          />
        </div>

        <div className="border-t border-border-primary pt-6">
          <h4 className="text-xs uppercase tracking-wider text-text-muted mb-3">Detection Thresholds</h4>
          <div className="space-y-4">
            <Input
              label="Global Confidence"
              type="range"
              min="0.1"
              max="0.9"
              step="0.05"
              value={config.confidence_threshold}
              onChange={(v) => onConfigChange({ confidence_threshold: parseFloat(v) })}
            />
            <Toggle
              checked={config.tracking_enabled}
              onChange={(v) => onConfigChange({ tracking_enabled: v })}
              label="Enable Multi-Object Tracking"
            />
          </div>
        </div>

      </div>
      <div className="modal-footer">
        <Button variant="secondary" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}

function StatsPanel({ stats }) {
  const metrics = [
    { label: 'Frames Processed', value: stats.frames_processed.toLocaleString(), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 00-2-2V8a2 2 0 00-2 2v8a2 2 0 002 2z" /></svg> },
    { label: 'Total Detections', value: stats.total_detections.toLocaleString(), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" /></svg> },
    { label: 'Active Alerts', value: stats.total_alerts.toLocaleString(), icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg> },
    { label: 'Avg Inference', value: `${stats.avg_inference_ms}ms`, icon: <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M12 8v4l3 3m6-3a9 9 0 11-18 0z" /></svg> },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-4">
      {metrics.map((m, i) => (
        <MetricCard key={i} {...m} />
      ))}
    </div>
  );
}

// ============================================================================
// MAIN APP
// ============================================================================

const AVAILABLE_PROMPTS = [
  { key: 'human', label: 'Human Detection & Tracking' },
  { key: 'vehicle', label: 'Vehicle Classification' },
  { key: 'face', label: 'Face Detection' },
  { key: 'anpr', label: 'License Plate Detection' },
  { key: 'suspicious', label: 'Suspicious Activity / Object' },
  { key: 'night_time', label: 'Night-Time Filter' }
];

export default function App() {
  const [frame, setFrame] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [config, setConfig] = useState({
    prompts: { human: true, vehicle: true, face: true, anpr: true, suspicious: false, night_time: false },
    geofence: [],
    camera_id: null,
    inference_mode: 'hybrid',
    confidence_threshold: 0.5,
    tracking_enabled: true,
    recording: false
  });
  const [cameras, setCameras] = useState([]);
  const [activeCameraId, setActiveCameraId] = useState(null);
  const [systemStats, setSystemStats] = useState({ cpu: null, gpu: null, mem: null, fps: 0, frames_processed: 0, total_detections: 0, avg_inference_ms: 0, detections: 0, tracks: 0, inference_available: false });
  const [connectionState, setConnectionState] = useState('connecting');
  const [time, setTime] = useState(new Date().toLocaleTimeString());
  const [isDrawing, setIsDrawing] = useState(false);
  const [alertFilter, setAlertFilter] = useState('ALL');
  const [cameraModal, setCameraModal] = useState({ open: false, editing: null });
  const [settingsModal, setSettingsModal] = useState(false);
  const wsRef = useRef(null);
  const configRef = useRef(config);

  // Time update
  useEffect(() => {
    const timer = setInterval(() => setTime(new Date().toLocaleTimeString()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    configRef.current = config;
  }, [config]);

  const requestCameras = useCallback(async () => {
    try {
      const response = await fetch('/api/cameras');
      if (!response.ok) throw new Error(`Camera request failed: ${response.status}`);
      const data = await response.json();
      setCameras(data.cameras || []);
    } catch (error) {
      console.error('Camera request failed:', error);
    }
  }, []);

  // WebSocket connection
  useEffect(() => {
    let reconnectTimer;
    let disposed = false;

    const connect = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const streamUrl = import.meta.env.VITE_WS_URL || `${protocol}://${window.location.hostname}:8000/ws/stream`;
      const socket = new WebSocket(streamUrl);
      wsRef.current = socket;
      setConnectionState('connecting');

      socket.onopen = () => {
        setConnectionState('connected');
        socket.send(JSON.stringify({ config: configRef.current }));
        requestCameras();
      };

      socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.frame) {
          setFrame(`data:image/jpeg;base64,${data.frame}`);
        }
        if (data.objects) {
          // Objects are handled in backend drawing
        }
        if (data.alerts && data.alerts.length > 0) {
          setAlerts(prev => [...data.alerts, ...prev].slice(0, 500));
        }
        if (data.stats) {
          setSystemStats(prev => ({ ...prev, ...data.stats }));
        }
        if (data.config) {
          setConfig(data.config);
        }
        if (data.cameras) {
          setCameras(data.cameras);
          setActiveCameraId(prev => prev || data.cameras[0]?.id || null);
        }
      } catch (e) {
        console.error('WS parse error:', e);
      }
      };

      socket.onerror = () => setConnectionState('error');
      socket.onclose = () => {
        if (!disposed) {
          setConnectionState('offline');
          reconnectTimer = window.setTimeout(connect, 3000);
        }
      };
    };

    connect();

    return () => {
      disposed = true;
      window.clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [requestCameras]);

  const onConfigChange = useCallback((updates) => {
    setConfig(prev => {
      const next = { ...prev, ...updates };
      if (updates.prompts) {
        next.prompts = { ...prev.prompts, ...updates.prompts };
      }
      return next;
    });
  }, []);

  useEffect(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ config }));
    }
  }, [config]);

  const handleCameraSelect = useCallback((cameraId) => {
    setActiveCameraId(cameraId);
    setFrame(null);
    onConfigChange({ camera_id: cameraId });
  }, [onConfigChange]);

  const handleAddCamera = useCallback(() => {
    setCameraModal({ open: true, editing: null });
  }, []);

  const handleEditCamera = useCallback((cam) => {
    setCameraModal({ open: true, editing: cam });
  }, []);

  const handleRemoveCamera = useCallback((cameraId) => {
    if (window.confirm('Remove this camera?')) {
      fetch(`/api/cameras/${encodeURIComponent(cameraId)}`, { method: 'DELETE' })
        .then(response => { if (!response.ok) throw new Error(`Remove failed: ${response.status}`); return requestCameras(); })
        .catch(error => console.error('Remove camera failed:', error));
    }
  }, [requestCameras]);

  const handleSaveCamera = useCallback((form) => {
    const payload = {
      source: form.sourceType === 'webcam' ? Number(form.source) : form.source,
      camera_id: form.camera_id || undefined,
      name: form.name || undefined,
      username: form.username || undefined,
      password: form.password || undefined,
      fps_target: Number(form.fps_target) || 30,
      resolution: form.resolution
    };
    const method = form.camera_id && cameraModal.editing ? 'PUT' : 'POST';
    const url = method === 'PUT' ? `/api/cameras/${encodeURIComponent(form.camera_id)}` : '/api/cameras';
    fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      .then(response => { if (!response.ok) throw new Error(`Camera save failed: ${response.status}`); return requestCameras(); })
      .catch(error => console.error('Save camera failed:', error));
  }, [cameraModal.editing, requestCameras]);

  const handleCanvasClick = useCallback(({ x, y }) => {
    if (!isDrawing) return;
    setConfig(prev => ({ ...prev, geofence: [...prev.geofence, [x, y]] }));
  }, [isDrawing]);

  const handleDrawToggle = useCallback(() => {
    setIsDrawing(prev => !prev);
  }, []);

  const handleClearGeofence = useCallback(() => {
    onConfigChange({ geofence: [] });
    setIsDrawing(false);
  }, [onConfigChange]);

  const handleDismissAlert = useCallback((alert) => {
    setAlerts(prev => prev.filter(a => a !== alert));
  }, []);

  const handleExportAlerts = useCallback(() => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(alerts, null, 2));
    const a = document.createElement('a');
    a.href = dataStr;
    a.download = "ibvap_alerts.json";
    a.click();
  }, [alerts]);

  const handleSnapshot = useCallback(() => {
    if (!frame) return;
    const a = document.createElement('a');
    a.href = frame;
    a.download = `snapshot_${Date.now()}.jpg`;
    a.click();
  }, [frame]);

  const activeCamera = cameras.find(c => c.id === activeCameraId);

  return (
    <div className="ibvap-layout h-screen">
      <Header
        stats={systemStats}
        onCameraSelect={handleCameraSelect}
        cameras={cameras}
        time={time}
        connectionState={connectionState}
        onOpenSettings={() => setSettingsModal(true)}
        onExportAlerts={handleExportAlerts}
        onSnapshot={handleSnapshot}
      />

      <main className="flex-1 flex overflow-hidden">
        {/* Left Sidebar - Camera Tree */}
        <CameraSidebar
          cameras={cameras}
          activeCameraId={activeCameraId}
          onSelect={handleCameraSelect}
          onAdd={handleAddCamera}
          onEdit={handleEditCamera}
          onRemove={handleRemoveCamera}
        />

        {/* Center - Video View */}
        <section className="flex-1 flex flex-col min-w-0">
          <StatsPanel stats={{
            frames_processed: systemStats.frames_processed,
            total_detections: systemStats.total_detections,
            total_alerts: alerts.length,
            avg_inference_ms: systemStats.avg_inference_ms,
            fps: systemStats.fps,
            detections: systemStats.detections,
            tracks: systemStats.tracks
          }} />

          <div className="flex-1 relative min-h-0">
            <VideoView
              frame={frame}
              geofence={config.geofence}
              isDrawing={isDrawing}
              onCanvasClick={handleCanvasClick}
              onDrawToggle={handleDrawToggle}
              onClearGeofence={handleClearGeofence}
              stats={{ inference_ms: systemStats.inference_ms || systemStats.avg_inference_ms, detections: systemStats.detections, tracks: systemStats.tracks, fps: systemStats.fps, inference_available: systemStats.inference_available }}
              cameraName={activeCamera?.name}
            />
          </div>
        </section>

        <ControlPanel
          config={config}
          onConfigChange={onConfigChange}
          availablePrompts={AVAILABLE_PROMPTS}
          inferenceAvailable={systemStats.inference_available}
        />

        {/* Right Sidebar - Alerts */}
        <AlertPanel
          alerts={alerts}
          onDismiss={handleDismissAlert}
          filter={alertFilter}
          onFilterChange={setAlertFilter}
        />
      </main>

      {/* Modals */}
      <CameraModal
        isOpen={cameraModal.open}
        onClose={() => setCameraModal({ open: false, editing: null })}
        onSave={handleSaveCamera}
        editingCamera={cameraModal.editing}
      />

      <SettingsModal
        isOpen={settingsModal}
        onClose={() => setSettingsModal(false)}
        config={config}
        onConfigChange={onConfigChange}
      />
    </div>
  );
}