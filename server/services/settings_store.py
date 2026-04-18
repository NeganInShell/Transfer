import json
from pathlib import Path
from threading import Lock

from ..config import DATA_DIR, PORT

SETTINGS_FILE = DATA_DIR / 'settings.json'
DEFAULT_SETTINGS = {
    'serverName': 'Negan Transfer',
    'defaultLanguage': 'fa',
    'refreshInterval': 5000,
    'preferredPort': PORT,
}


class SettingsStore:
    def __init__(self, path: Path = SETTINGS_FILE):
        self.path = path
        self._lock = Lock()
        self._settings = self._load()

    def _load(self):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
                return {**DEFAULT_SETTINGS, **data}
            except (json.JSONDecodeError, OSError):
                return dict(DEFAULT_SETTINGS)
        return dict(DEFAULT_SETTINGS)

    def get(self):
        with self._lock:
            return dict(self._settings)

    def update(self, patch):
        with self._lock:
            self._settings.update(patch)
            self.path.write_text(json.dumps(self._settings, indent=2, ensure_ascii=False), encoding='utf-8')
            return dict(self._settings)
