import React, { useState } from 'react';
import projectLogo from '../../../public/assets/brand/e2c.png';
import groupLogo from '../../../public/assets/brand/lenlu.png';
import './landing.css';

/* ---------------- HEX Decoder ---------------- */
function decodeHexToIp(hex) {
  try {
    const cleanHex = hex.trim().toUpperCase();
    if (!/^[0-9A-F]{8}$/.test(cleanHex)) return null;
    const octets = [];
    for (let i = 0; i < 8; i += 2) {
      octets.push(parseInt(cleanHex.substr(i, 2), 16));
    }
    if (octets.some(isNaN)) return null;
    return octets.join('.');
  } catch (e) { return null; }
}

/* ---------------- Landing Page ---------------- */
export default function LandingPage({ onConnect }) {
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [connecting, setConnecting] = useState(false);

  const handleConnect = async (e) => {
    e.preventDefault();
    setError('');
    const ip = decodeHexToIp(code.trim());
    if (!ip) {
      setError('Enter eight hexadecimal characters (0–9 or A–F).');
      return;
    }

    const apiUrl = `http://${ip}:8000`;
    setConnecting(true);

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    try {
      const res = await fetch(`${apiUrl}/api/health`, { signal: controller.signal });


      if (res.ok) {
        onConnect(apiUrl, `ws://${ip}:8000/ws/stream`);
      } else {
        throw new Error('Server returned error');
      }
    } catch {
      setError('Could not reach ' + ip + ' on port 8000. Check that the server is running and retry.');
    } finally {
      clearTimeout(timeout);
      setConnecting(false);
    }
  };

  return <main className="connect-page">
    <section className="connect-card" aria-labelledby="connect-title">
      <img width="100" src={projectLogo} alt="E2C Smart India Hackathon" />
      <h1 id="connect-title">E2C Sentinel CCTV</h1>
      <p>Connect to your camera server to view live feeds, review alerts, and run local detection.</p>
      <form onSubmit={handleConnect}>
        <label htmlFor="host-code">Network host code</label>
        <small id="host-help">Enter the eight-character hexadecimal code from your server.</small>
        <input id="host-code" value={code} onChange={e => { setCode(e.target.value); setError(''); }} autoComplete="off" spellCheck={false} aria-describedby="host-help" required />
        {error && <p role="alert">{error}</p>}
        <button disabled={connecting || !code.trim()}>{connecting ? 'Connecting…' : 'Open dashboard'}</button>
      </form>
      <div className="connect-publisher">A digital product of <img width="88" src={groupLogo} alt="Lenlu Groups" /></div>
    </section>
  </main>;
}
