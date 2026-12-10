import React, {useEffect, useRef, useState} from 'react';
import {sha256} from '@noble/hashes/sha2.js';
import './recording-desk.css';
import {bytesToHex} from '@noble/hashes/utils.js';

const catalogKey = 'e2c.browserEvidence';
const columns = ['name', 'sha256', 'bytes', 'status', 'checked'];
const integrity = {Catalogued: 'BASELINE', Verified: 'VERIFIED', Changed: 'MODIFIED', Unreadable: 'UNREADABLE'};

function readCatalog() {
  return JSON.parse(localStorage.getItem(catalogKey) || '[]');
}

async function fingerprint(blob) {
  const digest = sha256.create();
  const reader = blob.stream().getReader();
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) return bytesToHex(digest.digest());
      digest.update(value);
    }
  } finally {
    reader.releaseLock();
  }
}

function download(blob, name) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

function csvCell(value) {
  const text = String(value);
  const safe = /^[\s]*[=+@-]/.test(text) ? "'" + text : text;
  return '"' + safe.replaceAll('"', '""') + '"';
}

export default function RecordingDesk({onClose}) {
  const player = useRef(null);
  const [source, setSource] = useState('');
  const [zoom, setZoom] = useState(1);
  const [rows, setRows] = useState(readCatalog);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [batch, setBatch] = useState(null);
  useEffect(() => () => { if (source) URL.revokeObjectURL(source); }, [source]);
  useEffect(() => {
    function refresh(event) {
      if (event.key === catalogKey || event.key === null) {
        setRows(readCatalog());
        setBatch(null);
      }
    }
    window.addEventListener('storage', refresh);
    return () => window.removeEventListener('storage', refresh);
  }, []);

  async function inspect(files, verifyOnly) {
    if (new Set(files.map(file => file.name)).size !== files.length) {
      throw new Error('Choose one file per filename in each batch.');
    }
    const existing = new Set(readCatalog().map(row => row.name));
    const results = [];
    let skipped = 0;
    for (const file of files) {
      if (verifyOnly && !existing.has(file.name)) { skipped++; continue; }
      let digest;
      try {
        digest = await fingerprint(file);
      } catch (error) {
        if (!existing.has(file.name)) throw error;
      }
      results.push({name: file.name, bytes: file.size, digest, checked: new Date().toISOString()});
    }

    function commit() {
      // Compare against the latest saved baseline, including imports from other tabs.
      const current = new Map(readCatalog().map(row => [row.name, row]));
      const outcomes = new Map();
      for (const {name, bytes, digest, checked} of results) {
        const baseline = current.get(name);
        if (verifyOnly && !baseline) { skipped++; continue; }
        let row;
        if (baseline) {
          let status = 'Unreadable';
          if (digest) status = digest === baseline.sha256 ? 'Verified' : 'Changed';
          row = {...baseline, checked, status};
        } else {
          if (!digest) throw new Error('Could not read ' + name);
          row = {name, sha256: digest, bytes, status: 'Catalogued', checked};
        }
        current.set(name, row);
        outcomes.set(name, integrity[row.status]);
      }
      const next = Array.from(current.values());
      localStorage.setItem(catalogKey, JSON.stringify(next));
      setRows(next);
      setBatch(verifyOnly ? outcomes : null);
      if (verifyOnly) {
        const count = outcome => [...outcomes.values()].filter(value => value === outcome).length;
        setMessage(`Audit complete. ${count('VERIFIED')} verified · ${count('MODIFIED')} modified · ${count('UNREADABLE')} unreadable · ${next.length - outcomes.size} not selected · ${skipped} uncatalogued.`);
      } else {
        setMessage('Evidence catalog updated.');
      }
    }
    if (navigator.locks) await navigator.locks.request(catalogKey, commit);
    else commit();
  }

  async function run(action) {
    setBusy(true);
    setMessage('');
    try { await action(); }
    catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  }

  async function snapshot() {
    const video = player.current;
    if (!video?.videoWidth) throw new Error('Open a recording and wait for a frame.');
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
    if (!blob) throw new Error('Snapshot encoding failed.');
    const name = crypto.randomUUID() + '.png';
    await inspect([new File([blob], name)], false);
    download(blob, name);
    setMessage('Snapshot saved.');
  }

  function pickFiles(event, verifyOnly) {
    const files = Array.from(event.target.files);
    event.target.value = '';
    if (files.length) run(() => inspect(files, verifyOnly));
  }

  const reportRows = rows.map(row => ({
    ...row, integrity: integrity[row.status] || 'UNKNOWN',
    batch_result: batch ? batch.get(row.name) || 'NOT_SELECTED' : 'NO_BATCH',
  }));
  function exportReport(format) {
    if (format === 'json') {
      const report = {algorithm: 'SHA-256', exported_at: new Date().toISOString(), records: reportRows};
      download(new Blob([JSON.stringify(report, null, 2)], {type: 'application/json'}), 'evidence.json');
    } else {
      const fields = [...columns, 'integrity', 'batch_result'];
      const lines = [fields, ...reportRows.map(row => fields.map(key => row[key]))];
      const csv = lines.map(line => line.map(csvCell).join(',')).join('\r\n');
      download(new Blob([csv], {type: 'text/csv;charset=utf-8'}), 'evidence.csv');
    }
  }

  return <main className="recording-desk">
    <div className="desk-heading">
      <h1>Recordings and Evidence Desk</h1>
      <button className="btn-secondary" onClick={onClose} disabled={busy}>Back</button>
    </div>
    <div className="desk-layout">
      <section className="desk-panel" aria-label="Recording playback">
        <h2>Recording playback</h2>
        <label>Open recording <input type="file" accept="video/*" onChange={event => {
          const file = event.target.files[0];
          if (file) { setSource(URL.createObjectURL(file)); setZoom(1); setMessage(''); }
        }}/></label>
        <div className="desk-player">
          <video ref={player} src={source || undefined} controls autoPlay muted playsInline
            style={{transform:'scale(' + zoom + ')'}}
            onError={() => setMessage('Recording failed to decode. Choose a browser-supported video.')}/>
        </div>
        <label>Zoom · {zoom}× <input type="range" min="1" max="5" step=".25" value={zoom} onChange={e=>setZoom(Number(e.target.value))}/></label>
        <button className="btn-secondary" disabled={busy || !source} onClick={() => run(snapshot)}>Snap Frame</button>
      </section>
      <section className="desk-panel" aria-label="Evidence Desk">
        <h2>Evidence Desk</h2>
        <label>Add evidence files <input type="file" multiple disabled={busy} onChange={e => pickFiles(e, false)}/></label>
        <p>Files are matched by filename. Adding the same name again checks its original fingerprint.</p>
        <label>Verify evidence files <input type="file" multiple disabled={busy || !rows.length} onChange={e => pickFiles(e, true)}/></label>
        <div className="desk-actions">
          <button className="btn-secondary" disabled={busy || !rows.length} onClick={() => exportReport('csv')}>Export CSV</button>
          <button className="btn-secondary" disabled={busy || !rows.length} onClick={() => exportReport('json')}>Export JSON</button>
        </div>
        <p role="status">{busy ? 'Reading evidence…' : message}</p>
        <div className="desk-table" tabIndex={0} aria-label="Catalog entries" role="region">
          <table className="manifest-table"><thead><tr><th>File</th><th>Baseline SHA-256</th><th>Baseline bytes</th><th>Integrity</th><th>Last checked (UTC)</th>{batch && <th>This batch</th>}</tr></thead>
            <tbody>{reportRows.map(row=><tr key={row.name}><td>{row.name}</td><td><code>{row.sha256}</code>
              <button className="btn-secondary" onClick={() => run(async () => {
                await navigator.clipboard.writeText(row.sha256);
                setMessage('Fingerprint copied.');
              })} disabled={busy}>Copy SHA-256</button></td>
              <td>{row.bytes}</td><td>{row.status === 'Changed' ? 'Modified' : row.status}</td>
              <td>{row.checked}</td>{batch && <td>{row.batch_result}</td>}</tr>)}</tbody></table>
        </div>
      </section>
    </div>
  </main>;
}
