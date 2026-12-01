// SPDX-License-Identifier: AGPL-3.0-or-later
'use strict';
const $ = id => document.getElementById(id);
const senderKey = location.hash.startsWith('#sender=')
  ? location.hash.slice('#sender='.length) : sessionStorage.getItem('educast-sender-key');
const sender = Boolean(senderKey);
let ws, pc, stream, ready = false, candidates = [];
const status = text => $('status').textContent = text;
const rtcConfig = {iceServers: []};
function send(data) { if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(data)); }
function closePeer() { if (pc) pc.close(); pc = null; candidates = []; $('video').srcObject = null; $('fullscreen').hidden = true; }
function stop() { send({type: 'stop'}); closePeer(); if (stream) stream.getTracks().forEach(t => t.stop()); stream = null; $('start').disabled = false; $('stop').disabled = true; status('Transmisión detenida.'); }
function createPeer() {
  closePeer();
  const peer = new RTCPeerConnection(rtcConfig); pc = peer;
  peer.onicecandidate = e => { if (e.candidate) send({type:'candidate', candidate:e.candidate.toJSON()}); };
  peer.onconnectionstatechange = () => { if (pc !== peer) return; if (peer.connectionState === 'connected') status('Conexión establecida.'); if (['failed', 'disconnected'].includes(peer.connectionState)) status('Se perdió la conexión. Comprueba que ambos equipos están en la misma red y que esta permite conexiones entre dispositivos.'); };
  peer.ontrack = e => { $('video').srcObject = e.streams[0]; $('fullscreen').hidden = false; $('video').play().catch(() => status('Pulsa reproducir para ver la pantalla.')); };
  return peer;
}
async function offer() {
  if (!sender || !ready || !stream) return;
  const peer = createPeer(); stream.getTracks().forEach(t => peer.addTrack(t, stream));
  await peer.setLocalDescription(await peer.createOffer()); send({type:'offer', sdp:peer.localDescription});
}
async function handle(data) {
  if (data.type === 'peer-ready') { ready = true; status(sender ? 'Receptor conectado. Selecciona qué compartir.' : 'Conectado. Esperando a que el emisor comparta pantalla.'); await offer(); }
  else if (data.type === 'peer-left') { ready = false; closePeer(); status('El otro equipo se ha desconectado.'); }
  else if (data.type === 'stop') { closePeer(); status('El emisor ha detenido la transmisión.'); }
  else if (data.type === 'offer' && !sender) { const peer = createPeer(); await peer.setRemoteDescription(data.sdp); for (const c of candidates) await peer.addIceCandidate(c); candidates = []; await peer.setLocalDescription(await peer.createAnswer()); send({type:'answer', sdp:peer.localDescription}); }
  else if (data.type === 'answer' && sender && pc) { await pc.setRemoteDescription(data.sdp); for (const c of candidates) await pc.addIceCandidate(c); candidates = []; }
  else if (data.type === 'candidate') { if (pc && pc.remoteDescription) await pc.addIceCandidate(data.candidate); else candidates.push(data.candidate); }
}
function connect(query) {
  const scheme = location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${scheme}//${location.host}/ws?${query}`);
  ws.onopen = () => status(sender ? 'Preparado. Comparte la pantalla cuando quieras.' : 'PIN aceptado. Esperando a que se conecte el emisor en el portátil.');
  let messages = Promise.resolve();
  ws.onmessage = e => { messages = messages.then(() => handle(JSON.parse(e.data))).catch(err => status(`No se pudo establecer la transmisión: ${err.message}`)); };
  ws.onclose = () => { ready = false; if (sender && stream) { stream.getTracks().forEach(t => t.stop()); stream = null; $('start').disabled = true; $('stop').disabled = true; } closePeer(); status('No se pudo conectar o se cerró la sesión. Comprueba el PIN, la red y que EduCast siga funcionando.'); if (!sender) $('login').hidden = false; };
}
if (sender) {
  $('sender').hidden = false;
  sessionStorage.setItem('educast-sender-key', senderKey);
  history.replaceState(null, '', location.pathname);
  connect(new URLSearchParams({role:'sender', key: senderKey}));
  $('start').onclick = async () => {
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) throw new Error('Abre la dirección del emisor en localhost con un navegador compatible.');
      const height = Number($('resolution').value);
      stream = await navigator.mediaDevices.getDisplayMedia({video:{width:{ideal:Math.round(height*16/9)},height:{ideal:height},frameRate:{ideal:Number($('fps').value),max:Number($('fps').value)}},audio:false});
      stream.getVideoTracks()[0].onended = stop; $('start').disabled = true; $('stop').disabled = false;
      status('Pantalla compartida. Esperando al receptor si aún no está conectado.'); await offer();
    } catch (e) { status(`No se pudo compartir: ${e.message}`); }
  };
  $('stop').onclick = stop;
} else {
  $('viewer').hidden = false; status('Introduce el PIN que aparece en el equipo emisor.');
  $('login').onsubmit = e => { e.preventDefault(); $('login').hidden = true; connect(new URLSearchParams({role:'viewer',pin:$('pin').value})); };
  $('fullscreen').onclick = () => $('video').requestFullscreen().catch(() => status('No se pudo activar la pantalla completa.'));
}
