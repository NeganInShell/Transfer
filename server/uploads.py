# آپلود تک‌فایل و آپلود بخش‌بندی‌شده (chunked).
import contextlib
import pathlib
import secrets
import tempfile
import time

from aiohttp import web
from aiohttp.multipart import BodyPartReader

from .auth import get_session_device_folder
from .config import CHUNK_TIMEOUT, STREAM_CHUNK_SIZE, UPLOAD_CHUNK_SIZE
from .file_utils import (
    FILES_DIR,
    build_file_entry,
    ensure_authorized,
    ensure_unique_path,
    get_session_token,
    resolve_shared_path,
    sanitize_relative_path,
)
from .services.throttle import current_limit, throttle_to_rate
from .websocket import ws_manager

upload_sessions = {}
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
    limit = current_limit('uploadSpeedLimit')
    started = time.time()
    try:
        with tempfile.NamedTemporaryFile(delete=False, dir=save_path.parent, prefix='.upload-', suffix='.part') as temp_file:
            temp_path = pathlib.Path(temp_file.name)
            while True:
                chunk = await file_field.read_chunk(size=STREAM_CHUNK_SIZE)
                if not chunk:
                    break
                bytes_written += len(chunk)
                temp_file.write(chunk)
                if limit > 0:
                    await throttle_to_rate(bytes_written, started, limit)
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


def _is_upload_complete(session) -> bool:
    """True only if received intervals cover [0, size) exactly (no gaps/overshoot)."""
    intervals = sorted(
        (index * session['chunk_size'], index * session['chunk_size'] + length)
        for index, length in session['received_chunks'].items()
    )
    cursor = 0
    for start, end in intervals:
        if start > cursor or end <= cursor:
            return False
        if end > session['size']:
            return False
        cursor = max(cursor, end)
    return cursor == session['size']


def _expire_upload_session(session_id: str) -> bool:
    """Return True if the session is expired; remove it and its temp file."""
    session = upload_sessions.get(session_id)
    if session is None:
        return False
    if time.time() - session['created'] <= CHUNK_TIMEOUT:
        return False
    upload_sessions.pop(session_id, None)
    if session.get('temp_path'):
        with contextlib.suppress(Exception):
            pathlib.Path(session['temp_path']).unlink(missing_ok=True)
    return True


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
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    relative_path = payload.get('relativePath') or payload.get('path')
    if not relative_path:
        return web.Response(status=400, text='Missing relativePath')
    size = payload.get('size')
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        return web.Response(status=400, text='Invalid size')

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

    if len(upload_sessions) >= 20:
        return web.Response(status=429, text='Too many upload sessions')
    try:
        save_path = resolve_shared_path(rel, device_dir)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path = ensure_unique_path(save_path)
    except OSError:
        return web.Response(status=500, text='Error preparing upload')

    session_id = secrets.token_urlsafe(16)
    temp_path = str(save_path.parent / f'.upload-{session_id}.part')
    # Create the temp file up front so chunks can be written at any offset
    # (seek-based, order-independent) rather than appended on first use.
    try:
        pathlib.Path(temp_path).touch()
    except OSError:
        return web.Response(status=500, text='Error creating upload session')

    upload_sessions[session_id] = {
        'device_folder': device_folder,
        'save_path': save_path,
        'temp_path': temp_path,
        'size': int(size or 0),
        'chunk_size': chunk_size,
        'received_chunks': {},
        'created': time.time(),
        'started': time.time(),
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

    if session['size'] <= 0:
        return web.Response(status=400, text='Invalid upload size')
    offset = chunk_index * session['chunk_size']
    if offset >= session['size']:
        return web.Response(status=400, text='Invalid chunkIndex')

    # Chunk size must be small enough to be written safely; cap at a large
    # multiple of the streaming buffer to avoid huge memory allocations.
    max_chunk = UPLOAD_CHUNK_SIZE * 4
    if chunk_size and chunk_size > max_chunk:
        return web.Response(status=400, text='Chunk size too large')

    if _expire_upload_session(session_id):
        return web.Response(status=410, text='Upload session expired')
    if isinstance(chunk_size, int) and chunk_size <= 0:
        return web.Response(status=400, text='Invalid chunkSize')
    # Buffer first: validate before writing, so an overshoot can never
    # corrupt bytes belonging to a neighbouring chunk.
    body = b''
    while True:
        data = await request.content.read(STREAM_CHUNK_SIZE)
        if not data:
            break
        body += data
    if not body:
        return web.Response(status=400, text='Empty chunk')
    if isinstance(chunk_size, int) and chunk_size != len(body):
        return web.Response(status=400, text='Chunk size mismatch')
    if len(body) > session['size'] - offset:
        return web.Response(status=400, text='Chunk exceeds file size')
    try:
        with open(session['temp_path'], 'r+b') as temp_file:
            temp_file.seek(offset)
            temp_file.write(body)
    except OSError:
        return web.Response(status=500, text='Error writing chunk')
    session['received_chunks'][chunk_index] = len(body)
    session['received'] = _received_bytes(session)
    limit = current_limit('uploadSpeedLimit')
    if limit > 0:
        await throttle_to_rate(session['received'], session.get('started', time.time()), limit)
    _cleanup_expired_upload_sessions()
    return web.json_response({'status': 'ok', 'received': session['received'], 'totalSize': session['size']})


async def upload_complete(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    token = get_session_token(request)
    device_folder = get_session_device_folder(token)
    device_dir = FILES_DIR / device_folder

    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')
    if _expire_upload_session(session_id):
        return web.Response(status=410, text='Upload session expired')

    session = upload_sessions[session_id]
    if session['device_folder'] != device_folder:
        return web.Response(status=403, text='Forbidden')

    save_path = session['save_path']
    temp_path = session['temp_path']

    if not pathlib.Path(temp_path).exists() or pathlib.Path(temp_path).stat().st_size != session['size']:
        upload_sessions.pop(session_id, None)
        return web.Response(status=400, text='Temp file missing or incomplete')

    # Publish only when received intervals cover [0, size) exactly.
    if not _is_upload_complete(session):
        return web.Response(status=400, text='Upload is incomplete')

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
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')
    if _expire_upload_session(session_id):
        return web.Response(status=410, text='Upload session expired')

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
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    session_id = payload.get('sessionId')
    if not session_id or session_id not in upload_sessions:
        return web.Response(status=404, text='Session not found')
    if _expire_upload_session(session_id):
        return web.Response(status=410, text='Upload session expired')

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

