import asyncio
import contextlib
import json

from aiohttp import web


class WebSocketManager:
    def __init__(self):
        self._connections: dict[str, set[web.WebSocketResponse]] = {}
        self._lock: asyncio.Lock | None = None

    def _get_lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    async def connect(self, ws: web.WebSocketResponse, session_token: str):
        async with self._get_lock():
            if session_token not in self._connections:
                self._connections[session_token] = set()
            self._connections[session_token].add(ws)

    async def disconnect(self, ws: web.WebSocketResponse, session_token: str):
        async with self._get_lock():
            if session_token in self._connections:
                self._connections[session_token].discard(ws)
                if not self._connections[session_token]:
                    del self._connections[session_token]

    async def broadcast(self, message: dict, session_token: str | None = None):
        async with self._get_lock():
            if session_token:
                connections = self._connections.get(session_token, set()).copy()
            else:
                connections = set()
                for conns in self._connections.values():
                    connections.update(conns)

        data = json.dumps(message)
        for ws in connections:
            with contextlib.suppress(Exception):
                await ws.send_str(data)

    async def notify_file_uploaded(self, file_info: dict, session_token: str):
        await self.broadcast({'type': 'file_uploaded', 'file': file_info}, session_token)

    async def notify_file_deleted(self, file_path: str, session_token: str):
        await self.broadcast({'type': 'file_deleted', 'path': file_path}, session_token)

    async def notify_history_cleared(self, session_token: str):
        await self.broadcast({'type': 'history_cleared'}, session_token)

    async def notify_peer_update(self, peers: list):
        await self.broadcast({'type': 'peers_update', 'peers': peers})

    async def notify_client_update(self, clients: list, session_token: str | None = None):
        await self.broadcast({'type': 'clients_update', 'clients': clients}, session_token)


ws_manager = WebSocketManager()


async def websocket_handler(request: web.Request):
    from .auth import is_authorized

    token = request.cookies.get('session')
    if not token or not is_authorized(token):
        return web.Response(status=403, text='Unauthorized')

    ws = web.WebSocketResponse()
    await ws.prepare(request)

    await ws_manager.connect(ws, token)

    try:
        async for msg in ws:
            if msg.type == web.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    if data.get('type') == 'ping':
                        await ws.send_str(json.dumps({'type': 'pong'}))
                except json.JSONDecodeError:
                    pass
            elif msg.type in (web.WSMsgType.ERROR, web.WSMsgType.CLOSE):
                break
    finally:
        await ws_manager.disconnect(ws, token)

    return ws
