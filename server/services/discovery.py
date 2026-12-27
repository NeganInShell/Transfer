import asyncio
import inspect
import json
import socket
import time
from dataclasses import asdict, dataclass

from ..config import (
    APP_AUTHOR,
    APP_NAME,
    DISCOVERY_INTERVAL,
    DISCOVERY_MAGIC,
    DISCOVERY_PORT,
    DISCOVERY_TTL,
    PORT,
)
from ..network import get_local_ip


@dataclass
class PeerInfo:
    name: str
    author: str
    host: str
    ip: str
    port: int
    url: str
    last_seen: float


class DiscoveryService:
    def __init__(self, name_provider=None, port_provider=None):
        self.hostname = socket.gethostname()
        self.ip = get_local_ip()
        self._name_provider = name_provider or (lambda: APP_NAME)
        self._port_provider = port_provider or (lambda: PORT)
        self._peers: dict[str, PeerInfo] = {}
        self._tasks: list[asyncio.Task] = []
        self._stop_event = asyncio.Event()

    def start(self):
        if self._tasks:
            return
        self._stop_event.clear()
        loop = asyncio.get_running_loop()
        self._tasks = [
            loop.create_task(self._broadcast_loop()),
            loop.create_task(self._listen_loop()),
            loop.create_task(self._cleanup_loop()),
        ]

    def stop(self):
        self._stop_event.set()
        for task in self._tasks:
            task.cancel()
        self._tasks = []

    async def _call_provider(self, provider):
        if inspect.iscoroutinefunction(provider):
            return await provider()
        return provider()

    async def _build_payload(self):
        ip = get_local_ip()
        port = await self._call_provider(self._port_provider)
        name = await self._call_provider(self._name_provider)
        self.ip = ip
        return {
            'magic': DISCOVERY_MAGIC,
            'name': name,
            'author': APP_AUTHOR,
            'host': self.hostname,
            'ip': ip,
            'port': port,
            'url': f'http://{ip}:{port}',
            'timestamp': time.time(),
        }

    async def _broadcast_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        try:
            while not self._stop_event.is_set():
                payload = json.dumps(await self._build_payload()).encode('utf-8')
                try:
                    sock.sendto(payload, ('255.255.255.255', DISCOVERY_PORT))
                    self._register_peer(json.loads(payload.decode('utf-8')))
                except Exception:
                    pass
                await asyncio.sleep(DISCOVERY_INTERVAL)
        finally:
            sock.close()

    async def _listen_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        try:
            sock.bind(('', DISCOVERY_PORT))
            loop = asyncio.get_running_loop()
            while not self._stop_event.is_set():
                try:
                    data = await loop.sock_recv(sock, 8192)
                except Exception:
                    await asyncio.sleep(0.1)
                    continue
                try:
                    payload = json.loads(data.decode('utf-8'))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if not isinstance(payload, dict) or payload.get('magic') != DISCOVERY_MAGIC:
                    continue
                self._register_peer(payload)
        finally:
            sock.close()

    async def _cleanup_loop(self):
        while not self._stop_event.is_set():
            now = time.time()
            expired = [key for key, peer in self._peers.items() if now - peer.last_seen > DISCOVERY_TTL]
            for key in expired:
                self._peers.pop(key, None)
            await asyncio.sleep(2)

    def _register_peer(self, payload):
        if not isinstance(payload, dict):
            return
        ip = payload.get('ip')
        if not isinstance(ip, str):
            return
        import ipaddress
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            return
        try:
            port = int(payload.get('port', PORT))
        except (TypeError, ValueError):
            return
        if not 1024 <= port <= 65535:
            return
        ts = payload.get('timestamp')
        if isinstance(ts, (int, float)) and time.time() - ts > DISCOVERY_TTL + 30:
            return
        if ip == self.ip and port == self._port_provider():
            return
        peer = PeerInfo(
            name=payload.get('name', APP_NAME),
            author=payload.get('author', APP_AUTHOR),
            host=payload.get('host', 'unknown-host'),
            ip=ip,
            port=port,
            url=payload.get('url') or f'http://{ip}:{port}',
            last_seen=time.time(),
        )
        key = f'{peer.ip}:{peer.port}'
        self._peers[key] = peer

    def get_peers(self):
        return [asdict(peer) for peer in sorted(self._peers.values(), key=lambda item: (item.ip != self.ip, item.host))]
