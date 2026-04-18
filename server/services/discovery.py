import json
import socket
import threading
import time
from dataclasses import asdict, dataclass
from typing import Dict, List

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
        self._peers: Dict[str, PeerInfo] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._threads: List[threading.Thread] = []

    def start(self):
        if self._threads:
            return
        self._stop.clear()
        self._threads = [
            threading.Thread(target=self._broadcast_loop, daemon=True),
            threading.Thread(target=self._listen_loop, daemon=True),
            threading.Thread(target=self._cleanup_loop, daemon=True),
        ]
        for thread in self._threads:
            thread.start()

    def stop(self):
        self._stop.set()
        self._threads = []

    def _build_payload(self):
        ip = get_local_ip()
        port = self._port_provider()
        self.ip = ip
        return {
            'magic': DISCOVERY_MAGIC,
            'name': self._name_provider(),
            'author': APP_AUTHOR,
            'host': self.hostname,
            'ip': ip,
            'port': port,
            'url': f'http://{ip}:{port}',
            'timestamp': time.time(),
        }

    def _broadcast_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            while not self._stop.is_set():
                payload = json.dumps(self._build_payload()).encode('utf-8')
                sock.sendto(payload, ('255.255.255.255', DISCOVERY_PORT))
                self._register_peer(json.loads(payload.decode('utf-8')))
                self._stop.wait(DISCOVERY_INTERVAL)
        except OSError:
            pass
        finally:
            sock.close()

    def _listen_loop(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(('', DISCOVERY_PORT))
            sock.settimeout(1.0)
            while not self._stop.is_set():
                try:
                    data, _ = sock.recvfrom(8192)
                except socket.timeout:
                    continue
                except OSError:
                    break

                try:
                    payload = json.loads(data.decode('utf-8'))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue

                if payload.get('magic') != DISCOVERY_MAGIC:
                    continue
                self._register_peer(payload)
        finally:
            sock.close()

    def _cleanup_loop(self):
        while not self._stop.is_set():
            now = time.time()
            with self._lock:
                expired = [key for key, peer in self._peers.items() if now - peer.last_seen > DISCOVERY_TTL]
                for key in expired:
                    self._peers.pop(key, None)
            self._stop.wait(2)

    def _register_peer(self, payload):
        ip = payload.get('ip')
        port = int(payload.get('port', PORT))
        if not ip:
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
        with self._lock:
            self._peers[key] = peer

    def get_peers(self):
        with self._lock:
            return [asdict(peer) for peer in sorted(self._peers.values(), key=lambda item: (item.ip != self.ip, item.host))]
