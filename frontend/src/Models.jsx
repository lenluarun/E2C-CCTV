import Loading from './Loading.jsx';
import React, {useEffect, useState} from 'react';

export default function Models({api, close, onDetectorChange}) {
  const [models, setModels] = useState([]);
  const [busy, setBusy] = useState('');
  const [message, setMessage] = useState('');
  async function refresh() {
    const response = await fetch(api + '/api/models');
    if (!response.ok) throw Error('Could not read local models');
    setModels(await response.json());
  }
  useEffect(() => { refresh().catch(e => setMessage(e.message)); }, [api]);
  async function run(id, action) {
    setBusy(id);
    setMessage(action === 'download' ? 'Downloading model…' : 'Loading local weights…');
    try {
      const response = await fetch(api + '/api/models/' + id + '/' + action, {
        method: 'POST', headers: {Authorization: 'Bearer admin_secret'}
      });
      const data = await response.json();
      if (!response.ok) throw Error(data.detail);
      if (action !== 'download') onDetectorChange(id, action === 'start');
      await refresh();
      setMessage(data.message);
    } catch (e) { setMessage(e.message); }
    finally { setBusy(''); }
  }
  return <section style={{padding:32, maxWidth:850, margin:'auto', overflow:'auto', height:'100vh'}}>
    <button className="btn-secondary" onClick={close} disabled={!!busy}>Back to dashboard</button>
    {busy && <Loading label={message} />}
    <h1>Local models</h1>
    <p>Choose a detector for live video and uploaded images.</p>
    {models.map(m => <article key={m.id} className="panel-block" style={{padding:16,marginBottom:12}}>
      <h2>{m.name}</h2><p>{m.active ? 'Running locally' : m.installed ? 'Installed' : 'Available to download'}</p>
      <button className="btn-secondary" disabled={!!busy} onClick={() => run(m.id, m.active ? 'stop' : m.installed ? 'start' : 'download')}>
        {m.active ? 'Stop' : m.installed ? 'Start locally' : 'Download from Hugging Face'}
      </button>
    </article>)}
    <p role="status">{message}</p>
  </section>;
}
