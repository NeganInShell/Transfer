# عملیات فایل: فهرست، دانلود، حذف/تغییر نام/پوشه و ZIP.
import asyncio
import hashlib
import pathlib
import shutil
import tempfile
import zipfile
from urllib.parse import quote

from aiohttp import web

from .auth import get_session_device_folder
from .config import ZIP_DIR, ZIP_RETENTION_SECONDS
from .file_utils import (
    FILES_DIR,
    build_file_entry,
    ensure_authorized,
    get_session_token,
    resolve_shared_path,
    sanitize_relative_path,
)
from .services.throttle import current_limit, throttle_to_rate
from .websocket import ws_manager

_background_tasks: set[asyncio.Task] = set()

def _write_item_to_zip(zip_file: zipfile.ZipFile, source: pathlib.Path, root_name: str):
    if source.is_file():
        zip_file.write(source, arcname=root_name)
        return
    for child in source.rglob('*'):
        if child.is_file():
            zip_file.write(child, arcname=(pathlib.Path(root_name) / child.relative_to(source)).as_posix())
async def list_files(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    categories = {key: [] for key in ('images', 'videos', 'music', 'archives', 'documents', 'code', 'others')}
    device_dir.mkdir(parents=True, exist_ok=True)

    for entry in sorted(device_dir.rglob('*'), key=lambda path: path.stat().st_mtime, reverse=True):
        if not entry.is_file() or entry.name.startswith('.upload-'):
            continue
        file_entry = build_file_entry(entry, device_dir)
        categories[file_entry['category']].append(file_entry)

    return web.json_response(categories)


async def download(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    relative_path = sanitize_relative_path(request.match_info['name'])
    path = resolve_shared_path(relative_path, device_dir)
    if not path.exists() or not path.is_file():
        raise web.HTTPNotFound()

    filename = path.name.replace('"', '').replace('\r', '').replace('\n', '')
    limit = current_limit('downloadSpeedLimit')
    if limit <= 0:
        return web.FileResponse(path, headers={'Content-Disposition': f'attachment; filename="{filename}"'})
    import time as _time
    started = _time.time()
    sent = 0
    async def _gen():
        nonlocal sent
        with open(path, 'rb') as f:
            while True:
                data = f.read(65536)
                if not data:
                    break
                sent += len(data)
                await throttle_to_rate(sent, started, limit)
                yield data
    resp = web.StreamResponse(headers={'Content-Disposition': f'attachment; filename="{filename}"', 'Content-Length': str(path.stat().st_size)})
    await resp.prepare(request)
    try:
        async for chunk in _gen():
            await resp.write(chunk)
    finally:
        await resp.write_eof()
    return resp
async def clear_device_history(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    if device_dir.exists():
        shutil.rmtree(device_dir)
    device_dir.mkdir(parents=True, exist_ok=True)

    await ws_manager.notify_history_cleared(token)

    return web.json_response({'status': 'ok', 'message': 'History cleared'})


async def delete_file(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('path'), str):
        return web.Response(status=400, text='Invalid JSON payload')
    file_path = payload.get('path')
    if not file_path:
        return web.Response(status=400, text='Missing file path')

    relative_path = sanitize_relative_path(file_path)
    target = resolve_shared_path(relative_path, device_dir)

    if not target.exists() or not target.is_file():
        raise web.HTTPNotFound(text='File not found')

    target.unlink()
    await ws_manager.notify_file_deleted(str(relative_path), token)

    return web.json_response({'status': 'ok', 'message': 'File deleted'})


async def rename_file(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('oldPath'), str) or not isinstance(payload.get('newName'), str):
        return web.Response(status=400, text='Invalid JSON payload')
    old_path = payload.get('oldPath')
    new_name = payload.get('newName')

    if not old_path or not new_name:
        return web.Response(status=400, text='Missing oldPath or newName')

    new_name = new_name.strip()
    if not new_name or '/' in new_name or '\\' in new_name:
        return web.Response(status=400, text='Invalid new name')

    old_relative = sanitize_relative_path(old_path)
    old_target = resolve_shared_path(old_relative, device_dir)

    if not old_target.exists():
        raise web.HTTPNotFound(text='File not found')

    new_target = old_target.parent / new_name
    if new_target.exists():
        return web.Response(status=409, text='File with this name already exists')

    old_target.rename(new_target)

    new_entry = build_file_entry(new_target, device_dir)

    await ws_manager.notify_file_deleted(str(old_relative), token)
    await ws_manager.notify_file_uploaded(new_entry, token)

    return web.json_response({'status': 'ok', 'file': new_entry})


async def create_folder(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('name', ''), str):
        return web.Response(status=400, text='Invalid JSON payload')
    folder_name = payload.get('name', '').strip()

    if not folder_name or '/' in folder_name or '\\' in folder_name:
        return web.Response(status=400, text='Invalid folder name')

    folder_path = device_dir / folder_name
    if folder_path.exists():
        return web.Response(status=409, text='Folder already exists')

    folder_path.mkdir(parents=True, exist_ok=True)

    return web.json_response({'status': 'ok', 'name': folder_name})

async def download_zip(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('items', []), list) or any(not isinstance(x, str) for x in payload.get('items', [])):
        return web.Response(status=400, text='Invalid JSON payload')
    items = payload.get('items') or []
    if not items:
        raise web.HTTPBadRequest(text='No items selected')

    safe_items = []
    for item in items:
        relative_path = sanitize_relative_path(item)
        source = resolve_shared_path(relative_path, device_dir)
        if source.exists():
            safe_items.append((relative_path, source))
    if not safe_items:
        raise web.HTTPBadRequest(text='No valid items found')

    ZIP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=ZIP_DIR, prefix='bundle-', suffix='.zip') as temp_file:
        zip_path = pathlib.Path(temp_file.name)

    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative_path, source in safe_items:
            _write_item_to_zip(archive, source, relative_path.as_posix())

    async def cleanup_later(path: pathlib.Path):
        await asyncio.sleep(ZIP_RETENTION_SECONDS)
        path.unlink(missing_ok=True)

    task = asyncio.create_task(cleanup_later(zip_path))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return web.json_response({'url': f"/downloads/temp/{quote(zip_path.name)}", 'name': 'negan-transfer-bundle.zip'})
def file_hash(path, block_size=65536):
    hasher = hashlib.md5()
    try:
        with open(path, 'rb') as f:
            while True:
                data = f.read(block_size)
                if not data:
                    break
                hasher.update(data)
    except Exception:
        return None
    return hasher.hexdigest()
async def check_duplicate(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    filename = payload.get('name')
    size = payload.get('size', 0)

    if not filename:
        return web.json_response({'duplicate': False})

    existing_files = list(device_dir.rglob('*'))
    for entry in existing_files:
        if not entry.is_file() or entry.name.startswith('.upload-'):
            continue
        if entry.name == filename and entry.stat().st_size == size:
            return web.json_response({
                'duplicate': True,
                'existingFile': build_file_entry(entry, device_dir),
            })

    return web.json_response({'duplicate': False})
async def download_temp_zip(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')
    name = request.match_info['name']
    if not name.startswith('bundle-') or not name.endswith('.zip'):
        raise web.HTTPNotFound()
    path = ZIP_DIR / name
    if not path.exists() or not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers={'Content-Disposition': f'attachment; filename="{name}"'})

async def storage_info(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    total_size = 0
    file_count = 0
    if device_dir.exists():
        for entry in device_dir.rglob('*'):
            if entry.is_file() and not entry.name.startswith('.upload-'):
                total_size += entry.stat().st_size
                file_count += 1

    import shutil
    try:
        usage = shutil.disk_usage(str(FILES_DIR))
        disk_total = usage.total
        disk_free = usage.free
    except Exception:
        disk_total = 0
        disk_free = 0

    return web.json_response({
        'totalSize': total_size,
        'fileCount': file_count,
        'diskTotal': disk_total,
        'diskFree': disk_free,
    })
