#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""EduCast: local, single-viewer WebRTC signalling prototype."""
import argparse
import asyncio
import ipaddress
import json
import secrets
import socket
from pathlib import Path

from aiohttp import web, WSMsgType

ROOT = Path(__file__).parent
PIN = f'{secrets.randbelow(1000000):06d}'
OWNER = secrets.token_urlsafe(32)
peers = {'sender': None, 'viewer': None}
attempts = {}


def addresses():
    found = set()
    try:
        import fcntl
        import struct
        for _, name in socket.if_nameindex():
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                try:
                    packed = fcntl.ioctl(sock.fileno(), 0x8915, struct.pack('256s', name[:15].encode()))
                    ip = socket.inet_ntoa(packed[20:24])
                    if not ipaddress.ip_address(ip).is_loopback:
                        found.add((name, ip))
                except OSError:
                    pass
    except OSError:
        pass
    return sorted(found)


async def page(request):
    return web.FileResponse(ROOT / 'static' / 'index.html', headers={'Cache-Control': 'no-store'})


async def websocket(request):
    role = request.query.get('role')
    if role not in peers:
        raise web.HTTPBadRequest()
    if role == 'sender':
        if request.remote not in ('127.0.0.1', '::1') or not secrets.compare_digest(request.query.get('key', ''), OWNER):
            raise web.HTTPForbidden()
    else:
        # Bounded global attempts, reset only by restarting the session.
        if attempts.get('total', 0) >= 20:
            raise web.HTTPTooManyRequests(text='Demasiados intentos. Reinicia EduCast.')
        if not secrets.compare_digest(request.query.get('pin', ''), PIN):
            attempts['total'] = attempts.get('total', 0) + 1
            raise web.HTTPForbidden()
    if peers[role] is not None:
        raise web.HTTPConflict(text='Ya hay una conexión de este tipo.')
    ws = web.WebSocketResponse(max_msg_size=65536, heartbeat=20)
    await ws.prepare(request)
    peers[role] = ws
    other = 'viewer' if role == 'sender' else 'sender'
    try:
        if peers[other] is not None:
            await peers[other].send_json({'type': 'peer-ready'})
            await ws.send_json({'type': 'peer-ready'})
        async for message in ws:
            if message.type != WSMsgType.TEXT:
                continue
            try:
                data = json.loads(message.data)
                if not isinstance(data, dict) or data.get('type') not in ('offer', 'answer', 'candidate', 'stop'):
                    continue
                if peers[other] is not None:
                    await peers[other].send_json(data)
            except (ValueError, TypeError):
                continue
    finally:
        peers[role] = None
        if peers[other] is not None and not peers[other].closed:
            await peers[other].send_json({'type': 'peer-left'})
    return ws


async def cleanup(app):
    await asyncio.gather(*(ws.close() for ws in peers.values() if ws is not None), return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description='Prototipo local de EduCast')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('El puerto debe estar entre 1 y 65535')
    app = web.Application(client_max_size=65536)
    app.router.add_get('/', page)
    app.router.add_get('/ws', websocket)
    app.router.add_static('/static/', ROOT / 'static')
    app.on_shutdown.append(cleanup)
    print(f'Emisor (abre esta dirección solo en este equipo): http://127.0.0.1:{args.port}/#sender={OWNER}', flush=True)
    print(f'PIN temporal: {PIN}', flush=True)
    for name, ip in addresses():
        print(f'Receptor ({name}): http://{ip}:{args.port}/', flush=True)
    print('Detén EduCast con Ctrl+C. Comparte únicamente la URL del receptor y el PIN.', flush=True)
    web.run_app(app, host='0.0.0.0', port=args.port, print=None, access_log=None)


if __name__ == '__main__':
    main()
