import asyncio
import json
from pathlib import Path

from ..config import DATA_DIR, PORT

SETTINGS_FILE = DATA_DIR / 'settings.json'
DEFAULT_SETTINGS = {
    'serverName': 'Transfer',
    'defaultLanguage': 'fa',
    'refreshInterval': 5000,
    'preferredPort': PORT,
}


class SettingsStore:
    def __init__(self, path: Path = SETTINGS_FILE):
        self.path = path
        self._lock = asyncio.Lock()
        self._settings = self._load()

    def _load(self):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
                return {**DEFAULT_SETTINGS, **data}
            except (json.JSONDecodeError, OSError):
                return dict(DEFAULT_SETTINGS)
        return dict(DEFAULT_SETTINGS)

    async def get(self):
        async with self._lock:
            return dict(self._settings)

    async def update(self, patch):
        async with self._lock:
            self._settings.update(patch)
            await asyncio.to_thread(
                self.path.write_text,
                json.dumps(self._settings, indent=2, ensure_ascii=False),
                'utf-8',
            )
            return dict(self._settings)
