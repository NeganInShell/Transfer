import asyncio
import contextlib
import hashlib
import pathlib
import secrets
import shutil
import tempfile
import time
import zipfile
from datetime import datetime
from urllib.parse import quote

from aiohttp import web
from aiohttp.multipart import BodyPartReader

from .auth import get_session_device_folder, is_authorized
from .config import (
    CHUNK_TIMEOUT,
    MAX_SHARE_LINKS,
    SHARED_DIR,
    STREAM_CHUNK_SIZE,
    UPLOAD_CHUNK_SIZE,
    ZIP_DIR,
    ZIP_RETENTION_SECONDS,
)
from .websocket import ws_manager

upload_sessions = {}

# Keep references to background tasks so the event loop does not garbage
# collect them before they run to completion.
_background_tasks: set[asyncio.Task] = set()

FILES_DIR = SHARED_DIR

IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.tiff', '.svg', '.heic'}
VIDEO_EXT = {'.mp4', '.mkv', '.mov', '.avi', '.webm', '.flv', '.m4v'}
MUSIC_EXT = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'}
ARCHIVE_EXT = {'.zip', '.rar', '.7z', '.tar', '.gz', '.xz'}
DOC_EXT = {'.pdf', '.doc', '.docx', '.xlsx', '.pptx', '.txt', '.csv', '.md'}
CODE_EXT = {'.py', '.js', '.ts', '.html', '.css', '.json', '.c', '.cpp', '.go', '.rs', '.java', '.kt', '.sh'}


def get_session_cookie(request: web.Request):
    return request.cookies.get('session')


def get_session_token(request: web.Request) -> str:
    """Return the session cookie as a non-None string for authorized requests.

    Only call after ``ensure_authorized(request)`` has passed; that guard
    guarantees the session cookie exists and is valid, so it can be returned as
    a ``str`` and passed to helpers that expect a non-optional token.
    """
    token = get_session_cookie(request)
    if token is None:
        raise web.HTTPForbidden(text='Unauthorized')
    return token


def ensure_authorized(request: web.Request):
    token = get_session_cookie(request)
    return token and is_authorized(token)


def detect_category(name: str):
    ext = pathlib.Path(name).suffix.lower()
    if ext in IMAGE_EXT:
        return 'images'
    if ext in VIDEO_EXT:
        return 'videos'
    if ext in MUSIC_EXT:
        return 'music'
    if ext in ARCHIVE_EXT:
        return 'archives'
    if ext in DOC_EXT:
        return 'documents'
    if ext in CODE_EXT:
        return 'code'
    return 'others'


def sanitize_relative_path(value: str) -> pathlib.Path:
    cleaned = (value or '').replace('\\', '/').strip().strip('/')
    path = pathlib.PurePosixPath(cleaned)
    parts = [part for part in path.parts if part not in ('', '.', '..')]
    if not parts:
        raise web.HTTPBadRequest(text='Filename is missing')
    return pathlib.Path(*parts)


def resolve_shared_path(relative_path: pathlib.Path, base_dir: pathlib.Path | None = None) -> pathlib.Path:
    if base_dir is None:
        base_dir = FILES_DIR
    target = (base_dir / relative_path).resolve()
    base_root = base_dir.resolve()
    try:
        target.relative_to(base_root)
    except ValueError:
        raise web.HTTPForbidden(text='Invalid path') from None
    return target


def ensure_unique_path(target: pathlib.Path) -> pathlib.Path:
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    counter = 1
    while True:
        candidate = target.with_name(f'{stem} ({counter}){suffix}')
        if not candidate.exists():
            return candidate
        counter += 1


def build_file_entry(path: pathlib.Path, base_dir: pathlib.Path | None = None):
    if base_dir is None:
        base_dir = FILES_DIR
    stat = path.stat()
    rel = path.relative_to(base_dir).as_posix()
    return {
        'name': path.name,
        'relativePath': rel,
        'size': stat.st_size,
        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(timespec='seconds'),
        'downloadUrl': f"/download/{quote(rel, safe='')}",
        'category': detect_category(path.name),
    }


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
    return web.FileResponse(path, headers={'Content-Disposition': f'attachment; filename="{filename}"'})


async def upload(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    reader = await request.multipart()
    relative_path = None
    file_field: BodyPartReader | None = None

    while True:
        part = await reader.next()
        # Form-data fields are ``BodyPartReader`` parts; nested multipart parts
        # are not expected in this handler and would not carry a field name.
        if part is None or not isinstance(part, BodyPartReader):
            break
        if part.name == 'relativePath':
            relative_path = sanitize_relative_path(await part.text())
            continue
        if part.name == 'file':
            file_field = part
            break

    if file_field is None:
        return web.Response(status=400, text='Missing file field or incorrect field name')

    filename = file_field.filename or ''
    relative_path = relative_path or sanitize_relative_path(filename)

    save_path = resolve_shared_path(relative_path, device_dir)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path = ensure_unique_path(save_path)

    bytes_written = 0
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, dir=save_path.parent, prefix='.upload-', suffix='.part') as temp_file:
            temp_path = pathlib.Path(temp_file.name)
            while True:
                chunk = await file_field.read_chunk(size=STREAM_CHUNK_SIZE)
                if not chunk:
                    break
                temp_file.write(chunk)
                bytes_written += len(chunk)
            temp_file.flush()
            # Close before renaming so the file can be replaced on all platforms.
            temp_file.close()
            temp_path.replace(save_path)
    except Exception:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
        return web.Response(status=500, text='Error saving file')

    return web.json_response({'status': 'ok', 'file': build_file_entry(save_path, device_dir), 'size': bytes_written})


def _received_bytes(session):
    """Total bytes received, computed from the completed chunks.

    `received_chunks` maps chunk index -> actual byte length of that chunk. This
    is accurate even when chunks arrive out of order or are retried, since each
    chunk index is counted exactly once regardless of arrival order, and the
    final (shorter) chunk is accounted for with its real size.
    """
    total = session['size']
    chunk_size = session['chunk_size']
    received = 0
    for index, chunk_len in session['received_chunks'].items():
        start = index * chunk_size
        end = min(start + chunk_len, total)
        if end > start:
            received += end - start
    return received


def _cleanup_expired_upload_sessions():
    now = time.time()
    expired = [sid for sid, info in upload_sessions.items() if now - info['created'] > CHUNK_TIMEOUT]
    for sid in expired:
        info = upload_sessions.pop(sid, None)
        if info is None:
            continue
        temp_path = info.get('temp_path')
        if temp_path:
            with contextlib.suppress(Exception):
                pathlib.Path(temp_path).unlink(missing_ok=True)


async def upload_init(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    relative_path = payload.get('relativePath') or payload.get('path')
    if not relative_path:
        return web.Response(status=400, text='Missing relativePath')
    size = payload.get('size')

    # The client may propose a chunk size for this upload (used to place chunks
    # at fixed byte offsets on the server). Default to the standard size.
    chunk_size = UPLOAD_CHUNK_SIZE
    if payload.get('chunkSize'):
        try:
            chunk_size = int(payload['chunkSize'])
        except (TypeError, ValueError):
            return web.Response(status=400, text='Invalid chunkSize')
        if chunk_size <= 0 or chunk_size > UPLOAD_CHUNK_SIZE * 4:
            return web.Response(status=400, text='Invalid chunkSize')

    try:
        rel = sanitize_relative_path(relative_path)
    except web.HTTPBadRequest:
        raise

    save_path = resolve_shared_path(rel, device_dir)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path = ensure_unique_path(save_path)

    session_id = secrets.token_urlsafe(16)
    temp_path = str(save_path.parent / f'.upload-{session_id}.part')
    # Create the temp file up front so chunks can be written at any offset
    # (seek-based, order-independent) rather than appended on first use.
    pathlib.Path(temp_path).touch()

    upload_sessions[session_id] = {
        'device_folder': device_folder,
        'save_path': save_path,
        'temp_path': temp_path,
        'size': int(size or 0),
        'chunk_size': chunk_size,
        'received_chunks': {},
        'created': time.time(),
    }

    return web.json_response({
        'status': 'ok',
        'sessionId': session_id,
        'chunkSize': chunk_size,
        'totalSize': int(size or 0),
        'path': rel.as_posix(),
    })


async def upload_chunk(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)

    session_id = request.query.get('sessionId')
    chunk_index = request.query.get('chunkIndex')
    chunk_size = request.query.get('chunkSize')

    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')
    if not chunk_index:
        return web.Response(status=400, text='Missing chunkIndex')
    try:
        chunk_index = int(chunk_index)
    except ValueError:
        return web.Response(status=400, text='Missing chunkIndex')
    if chunk_index < 0:
        return web.Response(status=400, text='Invalid chunkIndex')
    chunk_size = None
    if chunk_size := request.query.get('chunkSize'):
        try:
            chunk_size = int(chunk_size)
        except ValueError:
            return web.Response(status=400, text='Invalid chunkSize')

    session = upload_sessions[session_id]
    if session['device_folder'] != device_folder:
        return web.Response(status=403, text='Forbidden')

    # Chunk size must be small enough to be written safely; cap at a large
    # multiple of the streaming buffer to avoid huge memory allocations.
    max_chunk = UPLOAD_CHUNK_SIZE * 4
    if chunk_size and chunk_size > max_chunk:
        return web.Response(status=400, text='Chunk size too large')

    # Write the chunk at its fixed byte offset so chunks are order-independent.
    # This allows the client to upload chunks in parallel and to resume a failed
    # upload from the last successful chunk (already-received bytes are kept).
    offset = chunk_index * session['chunk_size']
    received = 0
    with open(session['temp_path'], 'r+b') as temp_file:
        temp_file.seek(offset)
        while True:
            data = await request.content.read(STREAM_CHUNK_SIZE)
            if not data:
                break
            temp_file.write(data)
            received += len(data)

    # Record the actual number of bytes written for this chunk (the last chunk
    # of a file is shorter than chunk_size).
    session['received_chunks'][chunk_index] = received
    session['received'] = _received_bytes(session)

    _cleanup_expired_upload_sessions()

    return web.json_response({'status': 'ok', 'received': session['received'], 'totalSize': session['size']})


async def upload_complete(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')

    session = upload_sessions[session_id]
    if session['device_folder'] != device_folder:
        return web.Response(status=403, text='Forbidden')

    save_path = session['save_path']
    temp_path = session['temp_path']

    if not pathlib.Path(temp_path).exists():
        upload_sessions.pop(session_id, None)
        return web.Response(status=400, text='Temp file missing')

    try:
        pathlib.Path(temp_path).replace(save_path)
    except Exception:
        upload_sessions.pop(session_id, None)
        return web.Response(status=500, text='Error saving file')

    upload_sessions.pop(session_id, None)

    entry = build_file_entry(save_path, device_dir)
    await ws_manager.notify_file_uploaded(entry, token)

    return web.json_response({'status': 'ok', 'file': entry, 'size': session['size']})


async def upload_cancel(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)

    payload = await request.json()
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')

    session = upload_sessions[session_id]
    if session['device_folder'] != device_folder:
        return web.Response(status=403, text='Forbidden')

    temp_path = session['temp_path']
    upload_sessions.pop(session_id, None)
    with contextlib.suppress(Exception):
        pathlib.Path(temp_path).unlink(missing_ok=True)

    return web.json_response({'status': 'ok', 'message': 'Upload cancelled'})


async def upload_status(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)

    payload = await request.json()
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')

    session = upload_sessions[session_id]
    if session['device_folder'] != device_folder:
        return web.Response(status=403, text='Forbidden')

    received = _received_bytes(session)
    return web.json_response({
        'status': 'ok',
        'sessionId': session_id,
        'received': received,
        'totalSize': session['size'],
        'percent': round(received / session['size'] * 100, 1) if session['size'] else 0,
    })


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
    folder_name = payload.get('name', '').strip()

    if not folder_name or '/' in folder_name or '\\' in folder_name:
        return web.Response(status=400, text='Invalid folder name')

    folder_path = device_dir / folder_name
    if folder_path.exists():
        return web.Response(status=409, text='Folder already exists')

    folder_path.mkdir(parents=True, exist_ok=True)

    return web.json_response({'status': 'ok', 'name': folder_name})


share_links = {}


def _cleanup_expired_share_links():
    now = time.time()
    expired = [token for token, info in share_links.items()
               if now - info['created'] > info['expires_hours'] * 3600]
    for token in expired:
        share_links.pop(token, None)


def _evict_oldest_share_links(count_needed: int):
    _cleanup_expired_share_links()
    while len(share_links) + count_needed > MAX_SHARE_LINKS and share_links:
        oldest_token = min(share_links, key=lambda t: share_links[t]['created'])
        share_links.pop(oldest_token, None)


async def create_share_link(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    _cleanup_expired_share_links()
    _evict_oldest_share_links(1)

    if len(share_links) >= MAX_SHARE_LINKS:
        return web.json_response({'status': 'error', 'message': 'Share link limit reached'}, status=503)

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    file_path = payload.get('path')
    expires_hours = min(int(payload.get('expiresHours', 24)), 168)

    if not file_path:
        return web.Response(status=400, text='Missing file path')

    relative_path = sanitize_relative_path(file_path)
    target = resolve_shared_path(relative_path, device_dir)

    if not target.exists() or not target.is_file():
        raise web.HTTPNotFound(text='File not found')

    link_token = secrets.token_urlsafe(32)
    share_links[link_token] = {
        'path': str(target),
        'device_folder': device_folder,
        'created': time.time(),
        'expires_hours': expires_hours,
        'filename': target.name,
    }

    return web.json_response({
        'token': link_token,
        'expiresHours': expires_hours,
        'filename': target.name,
    })


async def shared_download(request: web.Request):
    link_token = request.match_info.get('token')
    if not link_token or link_token not in share_links:
        raise web.HTTPNotFound(text='Link not found or expired')

    link_info = share_links[link_token]
    now = time.time()
    if now - link_info['created'] > link_info['expires_hours'] * 3600:
        share_links.pop(link_token, None)
        raise web.HTTPNotFound(text='Link expired')

    file_path = pathlib.Path(link_info['path'])

    if not file_path.exists():
        raise web.HTTPNotFound(text='File no longer exists')

    return web.FileResponse(file_path, headers={
        'Content-Disposition': f'attachment; filename="{link_info["filename"]}"'
    })


def _write_item_to_zip(zip_file: zipfile.ZipFile, source: pathlib.Path, root_name: str):
    if source.is_file():
        zip_file.write(source, arcname=root_name)
        return
    for child in source.rglob('*'):
        if child.is_file():
            zip_file.write(child, arcname=(pathlib.Path(root_name) / child.relative_to(source)).as_posix())


async def download_zip(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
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
