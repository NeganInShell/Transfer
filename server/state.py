# وضعیت مشترک سرور.
from .config import APP_NAME, PORT
from .services.clients import ClientRegistry
from .services.discovery import DiscoveryService
from .services.settings_store import SettingsStore

SETTINGS = SettingsStore()
CLIENTS = ClientRegistry()
_settings_cache = {'serverName': APP_NAME, 'preferredPort': PORT}

def _sync_name_provider():
    return _settings_cache['serverName']

def _sync_port_provider():
    return _settings_cache['preferredPort']

DISCOVERY = DiscoveryService(name_provider=_sync_name_provider, port_provider=_sync_port_provider)
