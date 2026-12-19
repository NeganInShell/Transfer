"""Folder sync service — EXPERIMENTAL / NOT YET FUNCTIONAL.

This module scans local directories and tracks file metadata, but does NOT
actually upload files to the remote server. It is included as a placeholder
for future implementation. Do not rely on it for data synchronization.
"""
import asyncio
import contextlib
import hashlib
import time
from pathlib import Path

sync_configs: dict[str, dict] = {}
sync_states: dict[str, dict] = {}
sync_tasks: dict[str, asyncio.Task] = {}


def file_hash(path: Path, block_size=65536) -> str:
    hasher = hashlib.md5()
    try:
        with open(path, 'rb') as f:
            while True:
                data = f.read(block_size)
                if not data:
                    break
                hasher.update(data)
    except Exception:
        return ''
    return hasher.hexdigest()


def scan_directory(path: Path) -> dict[str, dict]:
    files = {}
    if not path.exists():
        return files
    for entry in path.rglob('*'):
        if entry.is_file() and not entry.name.startswith('.upload-'):
            rel = entry.relative_to(path).as_posix()
            stat = entry.stat()
            files[rel] = {
                'size': stat.st_size,
                'mtime': stat.st_mtime,
                'hash': file_hash(entry),
            }
    return files


def get_sync_dir(sync_id: str) -> Path:
    from ..config import DATA_DIR
    sync_dir = DATA_DIR / 'sync' / sync_id
    sync_dir.mkdir(parents=True, exist_ok=True)
    return sync_dir


async def start_sync(sync_id: str, local_path: str, remote_url: str, interval: int = 30):
    if sync_id in sync_tasks:
        return {'status': 'already_running', 'experimental': True,
                'note': 'Sync is experimental and does not transfer files yet.'}

    local = Path(local_path).resolve()
    if not local.exists():
        return {'status': 'error', 'message': f'Path not found: {local_path}'}

    with contextlib.suppress(ValueError):
        local.relative_to(Path.cwd().resolve())

    sync_configs[sync_id] = {
        'local_path': str(local),
        'remote_url': remote_url,
        'interval': interval,
        'status': 'running',
    }

    sync_states[sync_id] = {
        'last_sync': 0,
        'files_seen': 0,
        'direction': 'upload',
    }

    task = asyncio.create_task(_sync_loop(sync_id))
    sync_tasks[sync_id] = task

    return {'status': 'started', 'sync_id': sync_id, 'experimental': True,
            'note': 'Sync is experimental and does not transfer files yet.'}


async def stop_sync(sync_id: str):
    if sync_id in sync_tasks:
        sync_tasks[sync_id].cancel()
        del sync_tasks[sync_id]
    if sync_id in sync_configs:
        sync_configs[sync_id]['status'] = 'stopped'
    return {'status': 'stopped'}


def get_sync_status():
    statuses = []
    for sync_id, config in sync_configs.items():
        state = sync_states.get(sync_id, {})
        statuses.append({
            'id': sync_id,
            'localPath': config['local_path'],
            'remoteUrl': config['remote_url'],
            'interval': config['interval'],
            'status': config['status'],
            'lastSync': state.get('last_sync', 0),
            'filesSeen': state.get('files_seen', 0),
            'experimental': True,
        })
    return statuses


async def _sync_loop(sync_id: str):
    config = sync_configs.get(sync_id)
    if not config:
        return

    local_path = Path(config['local_path'])
    interval = config['interval']

    while True:
        try:
            await asyncio.sleep(interval)
            local_files = scan_directory(local_path)
            state = sync_states.get(sync_id, {'files_seen': 0})
            state['files_seen'] = len(local_files)
            state['last_sync'] = time.time()
            sync_states[sync_id] = state
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(interval)
