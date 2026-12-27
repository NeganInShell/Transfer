import asyncio
import contextlib
import json
import secrets

from aiohttp import web


class WebSocketManager:
    def __init__(self):
        self._connections: dict[str, set[web.WebSocketResponse]] = {}
        self._lock: asyncio.Lock | None = None
        # RTC (WebRTC) sessions: session_id -> {source, media_type, viewers}
        self._rtc_sessions: dict[str, dict] = {}

    def _get_lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    async def connect(self, ws: web.WebSocketResponse, session_token: str):
        async with self._get_lock():
            if session_token not in self._connections:
                self._connections[session_token] = set()
            self._connections[session_token].add(ws)
        # Tell this device about any streaming session that is already active so
        # it can show the "join" box and become a viewer (late joiner).
        await self.notify_active_rtc_sessions(ws, session_token)

    async def notify_active_rtc_sessions(self, ws: web.WebSocketResponse, session_token: str) -> None:
        """Send active RTC session info to a newly connected device (late joiner)."""
        async with self._get_lock():
            sessions = [
                {'type': 'rtc_start', 'sessionId': sid, 'mediaType': s['media_type'], 'sourceToken': s['source']}
                for sid, s in self._rtc_sessions.items()
                if s['source'] != session_token
            ]
        for session in sessions:
            with contextlib.suppress(Exception):
                await ws.send_str(json.dumps(session))

    async def disconnect(self, ws: web.WebSocketResponse, session_token: str):
        async with self._get_lock():
            if session_token in self._connections:
                self._connections[session_token].discard(ws)
                if not self._connections[session_token]:
                    del self._connections[session_token]

    async def send_to(self, token: str, message: dict) -> None:
        """Send a message to a single session (all of its open sockets)."""
        async with self._get_lock():
            connections = self._connections.get(token, set()).copy()

        data = json.dumps(message)
        for ws in connections:
            with contextlib.suppress(Exception):
                await ws.send_str(data)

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

    # --- WebRTC remote-control signaling (server is only the relay) ---

    async def rtc_start(self, session_token: str, media_type: str) -> str:
        """Start a new RTC session. Returns the session id.

        The source captures camera/screen; every other connected device is
        notified so it can offer to join the stream.
        """
        session_id = secrets.token_urlsafe(12)
        self._rtc_sessions[session_id] = {
            'source': session_token,
            'media_type': media_type,
            'viewers': set(),
        }
        await self.send_to(session_token, {'type': 'rtc_session_started', 'sessionId': session_id})
        async with self._get_lock():
            others = [t for t in self._connections if t != session_token]
        for token in others:
            await self.send_to(
                token,
                {'type': 'rtc_start', 'sessionId': session_id, 'mediaType': media_type, 'sourceToken': session_token},
            )
        return session_id

    async def rtc_join(self, session_token: str, session_id: str) -> bool:
        """Join an existing RTC session as a viewer. Returns True on success."""
        session = self._rtc_sessions.get(session_id)
        if not session or session['source'] == session_token:
            return False
        session['viewers'].add(session_token)
        await self.send_to(session['source'], {
            'type': 'rtc_viewers', 'sessionId': session_id, 'viewers': list(session['viewers']),
        })
        return True

    async def rtc_leave(self, session_token: str, session_id: str) -> None:
        session = self._rtc_sessions.get(session_id)
        if not session:
            return
        session['viewers'].discard(session_token)
        if not session['viewers']:
            del self._rtc_sessions[session_id]
        else:
            await self.send_to(session['source'], {
                'type': 'rtc_viewers', 'sessionId': session_id, 'viewers': list(session['viewers']),
            })

    async def rtc_stop(self, session_token: str, session_id: str) -> None:
        session = self._rtc_sessions.get(session_id)
        if session and session['source'] == session_token:
            self._rtc_sessions.pop(session_id, None)

    async def rtc_signal(self, session_token: str, to: str, data: dict) -> None:
        """Relay only between participants of a shared RTC session."""
        if not isinstance(data, dict) or len(str(data)) > 200000:
            return
        for session in self._rtc_sessions.values():
            participants = {session['source']} | set(session.get('viewers', set()))
            if session_token in participants and to in participants:
                await self.send_to(to, {'type': 'rtc', 'from': session_token, 'data': data})
                return
        return

    async def handle_message(self, ws: web.WebSocketResponse, session_token: str, data: dict) -> None:
        """Dispatch a single WebSocket message."""
        if not isinstance(data, dict):
            return
        mtype = data.get('type')
        if mtype == 'ping':
            await ws.send_str(json.dumps({'type': 'pong'}))
        elif mtype == 'rtc_start':
            await self.rtc_start(session_token, data.get('mediaType', 'camera'))
        elif mtype == 'rtc_join':
            await self.rtc_join(session_token, data.get('sessionId', ''))
        elif mtype == 'rtc_leave':
            await self.rtc_leave(session_token, data.get('sessionId', ''))
        elif mtype == 'rtc_stop':
            await self.rtc_stop(session_token, data.get('sessionId', ''))
        elif mtype == 'rtc':
            to = data.get('to')
            if to:
                await self.rtc_signal(session_token, to, data.get('data', {}))

    async def _cleanup_rtc_on_disconnect(self, session_token: str) -> None:
        """Drop any RTC session this token was part of when it disconnects."""
        for session_id, session in list(self._rtc_sessions.items()):
            if session['source'] == session_token:
                self._rtc_sessions.pop(session_id, None)
                continue
            if session_token in session['viewers']:
                session['viewers'].discard(session_token)
                if not session['viewers']:
                    self._rtc_sessions.pop(session_id, None)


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
                    from .auth import is_authorized
                    if not is_authorized(token):
                        break
                    await ws_manager.handle_message(ws, token, data)
                except json.JSONDecodeError:
                    pass
            elif msg.type in (web.WSMsgType.ERROR, web.WSMsgType.CLOSE):
                break
    finally:
        await ws_manager.disconnect(ws, token)
        await ws_manager._cleanup_rtc_on_disconnect(token)

    return ws
