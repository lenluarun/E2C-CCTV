import React, {useEffect, useRef, useState} from 'react';

const catalogKey = 'e2c.browserEvidence';
const columns = ['name', 'sha256', 'bytes', 'status', 'checked'];

async function fingerprint(blob) {
  const bytes = await crypto.subtle.digest('SHA-256', await blob.arrayBuffer());
  return Array.from(new Uint8Array(bytes), byte => byte.toString(16).padStart(2, '0')).join('');
}

function download(blob, name) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

export default function RecordingDesk({onClose}) {
  const player = useRef(null);
  const [source, setSource] = useState('');
  const [zoom, setZoom] = useState(1);
  const [rows, setRows] = useState(() => JSON.parse(localStorage.getItem(catalogKey) || '[]'));
  const [message, setMessage] = useState('');
  useEffect(() => () => { if (source) URL.revokeObjectURL(source); }, [source]);

  function store(row) {
    const current = JSON.parse(localStorage.getItem(catalogKey) || '[]');
    const next = [...current.filter(entry => entry.name !== row.name), row];
    localStorage.setItem(catalogKey, JSON.stringify(next));
    setRows(next);
  }

  async function snapshot() {
    try {
      const video = player.current;
      if (!video?.videoWidth) throw new Error('Open a recording and wait for a frame.');
      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext('2d').drawImage(video, 0, 0);
      const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
      if (!blob) throw new Error('Snapshot encoding failed.');
      const name = crypto.randomUUID() + '.png';
      store({name, sha256: await fingerprint(blob), bytes: blob.size, status: 'Catalogued', checked: new Date().toISOString()});
      download(blob, name);
      setMessage('Snapshot saved.');
    } catch (error) { setMessage(error.message); }
  }

  async function addFiles(files) {
    try {
      for (const file of files) {
        const digest = await fingerprint(file);
        const current = JSON.parse(localStorage.getItem(catalogKey) || '[]');
        const existing = current.find(row => row.name === file.name);
        const checked = new Date().toISOString();
        if (existing) {
          store({...existing, checked, status: digest === existing.sha256 ? 'Verified' : 'Changed'});
        } else {
          store({name: file.name, sha256: digest, bytes: file.size, status: 'Catalogued', checked});
        }
      }
      if (files.length) setMessage('Evidence catalog updated.');
    } catch (error) { setMessage(error.message); }
  }

  async function verify(file) {
    if (!file) return;
    try {
      const record = rows.find(row => row.name === file.name);
      if (!record) throw new Error('Choose a catalogued file with its original filename.');
      const status = await fingerprint(file) === record.sha256 ? 'Verified' : 'Changed';
      store({...record, status, checked: new Date().toISOString()});
      setMessage(status);
    } catch (error) { setMessage(error.message); }
  }

  function exportCsv() {
    const lines = [columns, ...rows.map(row => columns.map(column => row[column]))];
    download(new Blob([lines.map(line => line.map(value => {
      const text = String(value);
      const safe = /^[\s]*[=+@-]/.test(text) ? "'" + text : text;
      return '"' + safe.replaceAll('"', '""') + '"';
    }).join(',')).join('\r\n')], {type: 'text/csv'}), 'evidence.csv');
  }

  return <main className="panel-body">
    <button onClick={onClose}>Back</button>
    <h2>Recording playback</h2>
    <label>Open recording <input type="file" accept="video/*" onChange={event => {
      const file = event.target.files[0];
      if (file) { setSource(URL.createObjectURL(file)); setZoom(1); setMessage(''); }
    }}/></label>
    <div style={{overflow:'hidden', maxWidth:800}}>
      <video ref={player} src={source || undefined} controls autoPlay muted playsInline
        style={{width:'100%', transform:'scale(' + zoom + ')'}}
        onError={() => setMessage('Recording failed to decode. Choose a browser-supported video.')}/>
    </div>
    <label>Zoom <input type="range" min="1" max="5" step=".25" value={zoom} onChange={e=>setZoom(Number(e.target.value))}/>{zoom}×</label>
    <button onClick={snapshot}>Snap Frame</button>
    <h2>Evidence Desk</h2>
    <label>Add evidence files <input type="file" multiple onChange={e => {
      addFiles(Array.from(e.target.files)); e.target.value = '';
    }}/></label>
    <p>Files are matched by filename. Adding the same name again checks its original fingerprint.</p>
    <label>Verify evidence file <input type="file" onChange={e=>{verify(e.target.files[0]);e.target.value='';}}/></label>
    <button disabled={!rows.length} onClick={exportCsv}>Export CSV</button>
    <table><thead><tr>{columns.map(key=><th key={key}>{key}</th>)}</tr></thead>
      <tbody>{rows.map(row=><tr key={row.name}>{columns.map(key=><td key={key}>{row[key]}</td>)}</tr>)}</tbody></table>
    <p role="status">{message}</p>
  </main>;
}
