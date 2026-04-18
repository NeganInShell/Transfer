from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = PROJECT_ROOT / 'server'
WEB_DIR = PROJECT_ROOT / 'web'
DOCS_DIR = PROJECT_ROOT / 'docs'

DATA_DIR = PROJECT_ROOT / 'storage'
SHARED_DIR = PROJECT_ROOT / 'shared'
TEMP_DIR = DATA_DIR / 'temp'
ZIP_DIR = TEMP_DIR / 'zips'

HOST = '0.0.0.0'
PORT = 8000
SESSION_TTL = 3600
STREAM_CHUNK_SIZE = 1024 * 1024
UPLOAD_PARALLEL_LIMIT = 3
ZIP_RETENTION_SECONDS = 120

DISCOVERY_PORT = 54545
DISCOVERY_INTERVAL = 3
DISCOVERY_TTL = 12
DISCOVERY_MAGIC = 'NEGAN_TRANSFER_DISCOVERY_V1'

APP_NAME = 'Negan Transfer'
APP_TAGLINE = 'Fast local sharing for phone, laptop, desktop, and tablet.'
APP_AUTHOR = 'NeganInShell'

for directory in (DATA_DIR, SHARED_DIR, TEMP_DIR, ZIP_DIR, DOCS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
