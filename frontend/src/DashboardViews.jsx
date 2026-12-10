import React, {useEffect, useState} from 'react';
import {MapContainer, TileLayer, CircleMarker, Popup, useMap} from 'react-leaflet';

function Follow({point}) {
  const map = useMap();
  useEffect(() => { map.panTo(point); }, [map, point]);
  return null;
}

export function DeviceMap() {
  const [watch, setWatch] = useState(false);
  const [point, setPoint] = useState(null);
  const [status, setStatus] = useState('');
  useEffect(() => {
    if (!watch) return;
    if (!navigator.geolocation) {
      setStatus('Location requires a secure connection and device location access.');
      setWatch(false);
      return;
    }
    const id = navigator.geolocation.watchPosition(({coords}) => {
      setPoint([coords.latitude, coords.longitude]);
      setStatus('Accuracy ±' + Math.round(coords.accuracy) + ' m');
    }, e => { setStatus(e.message); setPoint(null); setWatch(false); },
    {enableHighAccuracy:true, maximumAge:10000, timeout:20000});
    return () => navigator.geolocation.clearWatch(id);
  }, [watch]);
  return <><button className="btn-secondary" onClick={() => {
    setPoint(null); setStatus(watch ? '' : 'Locating device…'); setWatch(!watch);
  }}>{watch ? 'Stop device location' : 'Use device location'}</button>
    <p role="status">{status}</p>
    {point && <MapContainer center={point} zoom={15} style={{height:250}}>
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors"/>
      <CircleMarker center={point} radius={7}><Popup>Device location</Popup></CircleMarker><Follow point={point}/>
    </MapContainer>}</>;
}

export function CameraTile({api, camera, select}) {
  const [image, setImage] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    let timer, current;
    async function refresh() {
      try {
        const r = await fetch(api + '/api/cameras/' + encodeURIComponent(camera.id) + '/preview', {
          headers:{Authorization:'Bearer admin_secret'}, signal:controller.signal});
        if (!r.ok) throw Error();
        const blob = await r.blob();
        if (controller.signal.aborted) return;
        if (current) URL.revokeObjectURL(current);
        current = URL.createObjectURL(blob);
        setImage(current);
      } catch { if (!controller.signal.aborted) setImage(''); }
      if (!controller.signal.aborted) timer = setTimeout(refresh, 750);
    }
    refresh();
    return () => { controller.abort(); clearTimeout(timer); if (current) URL.revokeObjectURL(current); };
  }, [api,camera.id]);
  return <button className="camera-tile" onClick={select}>
    {image ? <img src={image} alt={camera.name}/> : <span>Waiting for frame</span>}<b>{camera.name}</b>
  </button>;
}

export function DetectionLogs({api, view}) {
  const [logs,setLogs] = useState([]);
  const [status,setStatus] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function refresh() {
      try {
        const r = await fetch(api + '/api/detection-images',{headers:{Authorization:'Bearer admin_secret'},signal:controller.signal});
        if (!r.ok) throw Error('Could not read image logs');
        const items = await r.json();
        if (controller.signal.aborted) return;
        setLogs(items); setStatus(items.length ? '' : 'No saved detections');
      } catch(e) { if (!controller.signal.aborted) setStatus(e.message); }
      if (!controller.signal.aborted) timer = setTimeout(refresh,5000);
    }
    refresh();
    return () => {controller.abort();clearTimeout(timer);};
  },[api]);
  return <div className="panel-block"><div className="panel-title">Detection images</div>
    <div className="panel-body image-log">{status}{logs.map(log =>
      <button key={log.name} className="btn-secondary" onClick={() => view(api+'/'+log.url)}>
        {new Date(log.timestamp*1000).toLocaleString()}</button>)}</div></div>;
}
