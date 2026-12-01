import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer


async def test():
    app = web.Application()
    app.router.add_get('/', server.page)
    app.router.add_get('/ws', server.websocket)
    app.on_shutdown.append(server.cleanup)
    async with TestClient(TestServer(app)) as client:
        assert (await client.get('/')).status == 200
        assert (await client.get('/ws?role=viewer&pin=wrong')).status == 403
        sender = await client.ws_connect('/ws', params={'role': 'sender', 'key': server.OWNER})
        viewer = await client.ws_connect('/ws', params={'role': 'viewer', 'pin': server.PIN})
        assert (await sender.receive_json())['type'] == 'peer-ready'
        assert (await viewer.receive_json())['type'] == 'peer-ready'
        await sender.send_json({'type': 'offer', 'sdp': {'type': 'offer', 'sdp': 'test'}})
        assert (await viewer.receive_json())['type'] == 'offer'
        await viewer.close()
        assert (await sender.receive_json())['type'] == 'peer-left'
        await sender.close()
    print('OK: página, PIN, señalización y desconexión')


if __name__ == '__main__':
    asyncio.run(test())
