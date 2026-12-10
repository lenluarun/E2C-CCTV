import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {CameraModal, CameraRegistry, DashboardHeader, Modal, ZoomControls} from './DashboardControls';
import './sentinel.css';
import './windows.css';
import logo from '../../desktop/e2c.png?inline';
import publisher from '../../desktop/publisher.png?inline';

const api = () => window.pywebview.api;
const button = (label, click, disabled=false) =>
  <button className="btn-secondary" onClick={click} disabled={disabled}>{label}</button>;

function Panel({title, children}) {
  return <section className="panel-block"><div className="panel-title">{title}</div>
    <div className="panel-body">{children}</div></section>;
}

function Evidence({rows, run, reload}) {
  const [selected, select] = useState([]);
  const [busy, setBusy] = useState(false);
  const [summary, setSummary] = useState('');
  const change = action => run(async () => {
    setBusy(true);
    setSummary('');
    try {
      const message = await action();
      setSummary(message || '');
      return message;
    } finally {
      try { await reload(); } finally { setBusy(false); }
    }
  });
  const audit = paths => change(async () => {
    const counts = await api().verify(paths);
    return 'Audit complete. ' + Object.entries(counts).map(([status, count]) =>
      count + ' ' + status.toLowerCase()).join(' · ');
  });
  return <Panel title="Evidence Desk">
    <div className="actions">{button('Add files…', () => change(() => api().add_files()), busy)}
      {button('Verify selected', () => audit(selected), busy || !selected.length)}
      {button('Audit all files', () => audit(null), busy || !rows.length)}
      {button('Export CSV…', () => change(() => api().export('csv')), busy || !rows.length)}
      {button('Export JSON…', () => change(() => api().export('json')), busy || !rows.length)}</div>
    {busy && <p role="status">Working on the catalog…</p>}
    {summary && <p role="status">{summary}</p>}
    <div className="table-wrap"><table className="manifest-table"><thead><tr>
      <th>File</th><th>Baseline bytes</th><th>Integrity</th><th>Checked (UTC)</th>
    </tr></thead><tbody>{rows.map(r => <tr key={r.path}><td><label title={r.path}>
      <input type="checkbox" checked={selected.includes(r.path)} onChange={e => select(e.target.checked ?
        [...selected,r.path] : selected.filter(p => p !== r.path))}/> {r.name}</label>
      <details><summary>Fingerprint</summary><code>{r.sha256}</code>
        {button('Copy SHA-256', () => run(async () => {
          await navigator.clipboard.writeText(r.sha256);
          return 'Fingerprint copied.';
        }))}<p>{r.path}</p></details></td>
      <td>{r.bytes}</td><td>{r.status === 'Changed' ? 'Modified' : r.status}</td><td>{r.checked}</td></tr>)}</tbody></table></div>
    {!rows.length && <p>Add files or save a camera snapshot to start the catalog.</p>}
  </Panel>;
}

function Settings({config, set, run, check, version}) {
  const [requirements, showRequirements] = useState([]);
  const [installing, setInstalling] = useState(false);
  useEffect(() => { run(async () => showRequirements(await api().requirements())); }, []);
  const [progress, setProgress] = useState({running:false, lines:[]});
  useEffect(() => {
    let closed = false;
    let timer;
    async function refresh() {
      try {
        const next = await api().installation_progress();
        if (!closed) setProgress(next);
      } catch (error) {
        if (!closed) setProgress({running:false, lines:[String(error)]});
      }
      if (!closed) timer = setTimeout(refresh, 700);
    }
    refresh();
    return () => { closed = true; clearTimeout(timer); };
  }, []);
  const field = (key,value) => set({...config,[key]:value});
  const model = config.names[config.provider] || '';
  const action = task => run(() => api().model_action(task, config));
  return <Panel title="Model settings"><div className="fields">
    <label>Provider<select value={config.provider} onChange={e=>field('provider',e.target.value)}>
      <option>Ollama</option><option>OpenAI</option></select></label>
    <label>Model<input list="model-names" value={model} onChange={e=>field('names',{...config.names,[config.provider]:e.target.value})}/></label>
    <datalist id="model-names">{(config.provider==='Ollama'?['llama3.2:1b','gemma3:1b','qwen2.5:3b']:['gpt-4o-mini','gpt-4.1-mini']).map(n=><option key={n}>{n}</option>)}</datalist>
    <p>Model summaries use aggregate playback and catalog metrics.</p>
    <div className="actions">{button('Explain metrics',()=>action('summary'))}
      {config.provider==='Ollama' && <>{button('Install Ollama runtime',()=>action('install'))}{button('Download local model',()=>action('pull'))}</>}</div>
    <label>Local ONNX model <span>{config.onnx || 'No file selected'}</span></label>
    {button('Choose ONNX…',()=>run(async()=>{const p=await api().pick('onnx'); if(p) field('onnx',p);}))}
    <label>Test input size<select value={config.size} onChange={e=>field('size',e.target.value)}>
      {['320','640','1280'].map(s=><option key={s}>{s}</option>)}</select></label>
    {button('Test synthetic frame',()=>action('test'),!config.onnx)}
    <h3>Reference analytics requirements</h3>
    <p>The Windows viewer includes its decoder. The optional Python analytics packages use a separate environment.</p>
    <ul>{requirements.map(row => <li key={row}>{row}</li>)}</ul>
    {button(installing || progress.running ? "Installing..." : "Install requirements", () => run(async () => {
      setInstalling(true);
      try { showRequirements(await api().install_requirements()); return "Analytics requirements installed."; }
      finally { setInstalling(false); showRequirements(await api().requirements()); }
    }), installing || progress.running)}
    {progress.lines.length > 0 && <section aria-label="Installation log">
      <h3>Installation log</h3>
      <pre tabIndex={0} style={{maxHeight:280, overflow:'auto', whiteSpace:'pre-wrap', overflowWrap:'anywhere'}}>{progress.lines.join('\n')}</pre>
    </section>}
    <h3>Windows updates · {version}</h3>
    <label><input type="checkbox" checked={config.updates} onChange={e=>field('updates',e.target.checked)}/> Check at startup and daily</label>
    <div className="actions">{button('Check now',()=>run(check))}
      {button('Save settings',()=>run(async()=>{await api().save_settings(config); return 'Settings saved.';}))}</div>
  </div></Panel>;
}

function WindowsDashboard() {
  const [ready, setReady] = useState(false), [tab,setTab] = useState('Camera dashboard');
  const [cameras,setCameras] = useState([]), [rows,setRows] = useState([]), [config,setConfig] = useState(null);
  const [version,setVersion] = useState(''), [update,setUpdate] = useState(''), [log,setLog] = useState('Opening dashboard…');
  const [modal,setModal] = useState({open:false}), [preview,setPreview] = useState({}), [image,setImage] = useState('');
  const [zoom,setZoom] = useState(1);
  const [history, setHistory] = useState([]);
  useEffect(() => {
    const entry = {time: new Date().toISOString(), message: log};
    setHistory(previous => [...previous.slice(-99), entry]);
  }, [log]);
  useEffect(() => {
    if (preview.status) setLog(preview.paused ? 'Playback paused' : preview.status);
  }, [preview.id, preview.status, preview.paused]);
  const reload = async () => setRows(await api().evidence());
  async function run(fn) {
    try { const result = await fn(); if (typeof result === 'string') setLog(result); }
    catch(err) { setLog(err.message || String(err)); }
  }
  async function check() {
    const next = await api().check_update();
    if (next) setUpdate(next);
    else return 'No newer compatible release available.';
  }
  useEffect(()=>{
    async function init() {
      await run(async()=>{
        const state=await api().state();
        setCameras(state.cameras); setRows(state.evidence); setConfig(state.settings);
        setVersion(state.version); setReady(true); setLog('Dashboard ready.');
      });
    }
    if(window.pywebview?.api) init();
    else window.addEventListener('pywebviewready',init,{once:true});
    return ()=>window.removeEventListener('pywebviewready',init);
  },[]);
  useEffect(()=>{
    if(!ready) return;
    let live=true, timer;
    async function tick(){
      let interval=300;
      try { const p=await api().preview(); if(!live)return;
        setPreview(p); if(p.image)setImage(p.image); else if(!p.count)setImage('');
        interval=p.interval;
      } catch(err){ if(live)setLog(err.message); }
      if(live)timer=setTimeout(tick,interval);
    }
    tick(); return ()=>{live=false;clearTimeout(timer);};
  },[ready]);
  useEffect(()=>{
    if(!ready || !config?.updates)return;
    const silent=()=>check().catch(()=>{});
    const first=setTimeout(silent,3000), daily=setInterval(silent,86400000);
    return ()=>{clearTimeout(first);clearInterval(daily);};
  },[ready,config?.updates]);

  const play=id=>run(async()=>{await api().play(id);setImage('');setZoom(1);setTab('Camera dashboard');});
  async function save(form) {
    const item=await api().save_camera(form,modal.editing?.id || '');
    setCameras((await api().state()).cameras); await play(item.id);
  }
  async function remove(id){
    await api().remove_camera(id); setCameras((await api().state()).cameras);
  }
  const snap=()=>run(async()=>{await api().snapshot();await reload();return 'Snapshot added to Evidence Desk.';});
  const active=cameras.find(c=>c.id===preview.id);
  return <>
    <DashboardHeader title="E2C CCTV" badge="WINDOWS" logo={logo}><nav className="actions" aria-label="Workspace">
      {['Camera dashboard','Evidence Desk','Model settings'].map(name=><button key={name} className={tab===name?'btn-primary':'btn-secondary'}
        onClick={()=>setTab(name)} aria-current={tab===name?'page':undefined}>{name}</button>)}</nav></DashboardHeader>
    <div className="workspace-grid">
      <aside className="sidebar"><Panel title="Optical source & sensor pipeline">
        <CameraRegistry cameras={cameras.map(c=>({...c,healthy:c.id===preview.id && !!image, fps:c.fps_target}))}
          activeCameraId={preview.id} handleCameraSelect={play} setCameraModal={setModal} handleRemoveCamera={id=>run(()=>remove(id))}/>
        <div className="actions">{button('+ Add Camera',()=>setModal({open:true}),!ready)}
          {button('Open recording…',()=>run(async()=>{const path=await api().pick('recording');if(!path)return;
            await save({sourceType:'file',source:path,name:path.split(/[\\/]/).pop(),fps_target:30,camera_id:''});}),!ready)}</div>
      </Panel><Panel title="Playback controls"><div className="actions">
        {button(preview.paused?'Resume':'Pause',()=>run(()=>api().pause()),active?.source_type!=='file')}
        {button('Replay',()=>play(active.id),active?.source_type!=='file')}
        {button('Stop',()=>run(()=>api().stop()),!active)}
        {button('Snap Frame',snap,!image)}</div></Panel></aside>
      {tab==='Camera dashboard'?<main className="viewport-container"><div className="viewport-hud"><div className="hud-top-bar">
        <span className="hud-pill">Resolution: <b>{preview.width || 0} × {preview.height || 0}</b></span>
        <span className="hud-pill">Zoom: <b>{zoom.toFixed(2)}x</b></span></div></div>
        <ZoomControls stepZoom={factor=>setZoom(z=>Math.max(.25,Math.min(5,z*factor)))} resetCanvasView={()=>setZoom(1)}/>
        <div className="viewport-canvas-host">{image?<img id="camera-frame" src={image} alt="Current camera frame" style={{transform:'scale('+zoom+')'}}/>:
          <p>{active?preview.status:'Select a camera or open a recording.'}</p>}</div></main>:
        <main className="desktop-page">{tab==='Evidence Desk'?<Evidence rows={rows} run={run} reload={reload}/>:
          config && <Settings config={config} set={setConfig} run={run} check={check} version={version}/>}</main>}
      <aside className="sidebar right"><Panel title="Source metrics"><div className="metrics-grid">
        {[['Source',active?.name || '—'],['Frames received',preview.count || 0],['Average preview FPS',preview.average_preview_fps ?? 0],['Playback',preview.paused?'Paused':preview.status || 'Ready'],['Evidence files',rows.length]].map(([k,v])=>
          <div className="metric-card" key={k}><div className="metric-label">{k}</div><div className="metric-value">{v}</div></div>)}</div></Panel>
        <Panel title="Session log"><ol style={{maxHeight:240, overflowY:'auto'}}>
          {[...history].reverse().map((entry,index)=><li key={index}><time dateTime={entry.time}>{entry.time.slice(11,19)} UTC</time> {entry.message}</li>)}
        </ol></Panel></aside>
    </div>
    <footer><div className="footer-log" role="status">{log}</div><img src={publisher} alt="A digital product by LENLU Groups"/></footer>
    <CameraModal isOpen={modal.open} editingCamera={modal.editing} onClose={()=>setModal({open:false})} onSave={f=>run(()=>save(f))} browseFile={()=>api().pick('recording')}/>
    <Modal isOpen={!!update} title="E2C update available" onClose={()=>setUpdate('')}
      footer={<div className="actions">{button('Remind me later',()=>setUpdate(''))}{button('Install update',()=>run(async()=>{
        const v=update;setUpdate('');await api().install_update(v);
      }))}</div>}>Download and install E2C {update}?</Modal>
  </>;
}
createRoot(document.getElementById('root')).render(<WindowsDashboard/>);
