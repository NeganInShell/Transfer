import asyncio
import re
import time

CLIENT_TTL = 1800


def _cleanup_text(value: str) -> str:
    return re.sub(r'\s+', ' ', (value or '').replace('_', ' ')).strip()


def detect_device_name(payload, user_agent: str) -> str:
    explicit = _cleanup_text(payload.get('deviceName', ''))
    if explicit:
        return explicit

    model = _cleanup_text(payload.get('model', ''))
    platform = _cleanup_text(payload.get('platform', ''))
    browser = _cleanup_text(payload.get('browser', ''))
    mobile = bool(payload.get('mobile'))

    if model and model.lower() not in {'unknown', 'generic'}:
        if platform and platform.lower() not in model.lower():
            return f'{platform} {model}'.strip()
        return model

    ua = user_agent or ''
    android_match = re.search(r'Android [^;]+; ([^;\)]+)', ua)
    iphone_match = 'iPhone' if 'iPhone' in ua else ''
    ipad_match = 'iPad' if 'iPad' in ua else ''

    if android_match:
        candidate = _cleanup_text(android_match.group(1))
        if candidate and 'Build' not in candidate:
            return candidate
        if candidate:
            return candidate.split('Build')[0].strip()
    if iphone_match:
        return 'iPhone'
    if ipad_match:
        return 'iPad'
    if mobile and platform:
        return f'{platform} Phone'
    if platform and browser:
        return f'{platform} - {browser}'
    if platform:
        return platform
    return 'Unknown Device'


class ClientRegistry:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._clients = {}

    async def register(self, session_token: str, payload, user_agent: str):
        now = time.time()
        entry = {
            'deviceName': detect_device_name(payload, user_agent),
            'platform': _cleanup_text(payload.get('platform', '')),
            'browser': _cleanup_text(payload.get('browser', '')),
            'model': _cleanup_text(payload.get('model', '')),
            'mobile': bool(payload.get('mobile')),
            'lastSeen': now,
        }
        async with self._lock:
            self._clients[session_token] = entry
            self._cleanup(now)
        return dict(entry)

    async def get(self, session_token: str):
        now = time.time()
        async with self._lock:
            self._cleanup(now)
            entry = self._clients.get(session_token)
            return dict(entry) if entry else None

    async def list_clients(self):
        now = time.time()
        async with self._lock:
            self._cleanup(now)
            return [dict(value) for value in sorted(self._clients.values(), key=lambda item: item['lastSeen'], reverse=True)]

    def _cleanup(self, now):
        expired = [token for token, data in self._clients.items() if now - data['lastSeen'] > CLIENT_TTL]
        for token in expired:
            self._clients.pop(token, None)
