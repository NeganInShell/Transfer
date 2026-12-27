# ذخیره و بارگذاری تنظیمات؛ فقط داده‌های معتبر از فایل پذیرفته می‌شود.
import asyncio
import json
import os
from pathlib import Path

from ..config import DATA_DIR, PORT

SETTINGS_FILE = DATA_DIR / 'settings.json'
DEFAULT_SETTINGS = {
    'serverName': 'Transfer',
    'defaultLanguage': 'fa',
    'refreshInterval': 5000,
    'preferredPort': PORT,
    'uploadSpeedLimit': 0,
    'downloadSpeedLimit': 0,
}

def _validate_settings(data):
    if not isinstance(data, dict):
        return dict(DEFAULT_SETTINGS)
    result = dict(DEFAULT_SETTINGS)
    if isinstance(data.get('serverName'), str) and data['serverName'].strip() and len(data['serverName']) <= 64 and all(ord(c) >= 32 for c in data['serverName']):
        result['serverName'] = data['serverName'].strip()
    if data.get('defaultLanguage') in ('fa', 'en'):
        result['defaultLanguage'] = data['defaultLanguage']
    for name, lo, hi in (('refreshInterval', 2000, 30000), ('uploadSpeedLimit', 0, 1000), ('downloadSpeedLimit', 0, 1000)):
        value = data.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and lo <= value <= hi:
            result[name] = value
    if isinstance(data.get('preferredPort'), int) and not isinstance(data.get('preferredPort'), bool) and 1024 <= data['preferredPort'] <= 65535:
        result['preferredPort'] = data['preferredPort']
    return result


class SettingsStore:
    def __init__(self, path: Path = SETTINGS_FILE):
        self.path = path
        self._lock = asyncio.Lock()
        self._settings = self._load()

    def _load(self):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
                return _validate_settings(data)
            except (json.JSONDecodeError, OSError, TypeError):
                return dict(DEFAULT_SETTINGS)
        return dict(DEFAULT_SETTINGS)

    async def get(self):
        async with self._lock:
            return dict(self._settings)

    async def update(self, patch):
        async with self._lock:
            self._settings.update(patch)
            tmp = self.path.with_name(self.path.name + '.tmp')
            tmp.write_text(json.dumps(self._settings, indent=2, ensure_ascii=False), 'utf-8')
            os.replace(tmp, self.path)
            return dict(self._settings)
