import asyncio
import pathlib
import tempfile
import zipfile
from datetime import datetime
from urllib.parse import quote

from aiohttp import web

from .auth import is_authorized
from .config import SHARED_DIR, STREAM_CHUNK_SIZE, ZIP_DIR, ZIP_RETENTION_SECONDS

FILES_DIR = SHARED_DIR

IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.tiff', '.svg', '.heic'}
VIDEO_EXT = {'.mp4', '.mkv', '.mov', '.avi', '.webm', '.flv', '.m4v'}
MUSIC_EXT = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'}
ARCHIVE_EXT = {'.zip', '.rar', '.7z', '.tar', '.gz', '.xz'}
DOC_EXT = {'.pdf', '.doc', '.docx', '.xlsx', '.pptx', '.txt', '.csv', '.md'}
CODE_EXT = {'.py', '.js', '.ts', '.html', '.css', '.json', '.c', '.cpp', '.go', '.rs', '.java', '.kt', '.sh'}


def get_session_cookie(request: web.Request):
    return request.cookies.get('session')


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


def resolve_shared_path(relative_path: pathlib.Path) -> pathlib.Path:
    target = (FILES_DIR / relative_path).resolve()
    files_root = FILES_DIR.resolve()
    if not str(target).startswith(str(files_root)):
        raise web.HTTPForbidden(text='Invalid path')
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


def build_file_entry(path: pathlib.Path):
    stat = path.stat()
    rel = path.relative_to(FILES_DIR).as_posix()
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

    categories = {key: [] for key in ('images', 'videos', 'music', 'archives', 'documents', 'code', 'others')}
    FILES_DIR.mkdir(parents=True, exist_ok=True)

    for entry in sorted(FILES_DIR.rglob('*'), key=lambda path: path.stat().st_mtime, reverse=True):
        if not entry.is_file() or entry.name.startswith('.upload-'):
            continue
        file_entry = build_file_entry(entry)
        categories[file_entry['category']].append(file_entry)

    return web.json_response(categories)


async def download(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    relative_path = sanitize_relative_path(request.match_info['name'])
    path = resolve_shared_path(relative_path)
    if not path.exists() or not path.is_file():
        raise web.HTTPNotFound()

    filename = path.name.replace('"', '')
    return web.FileResponse(path, headers={'Content-Disposition': f'attachment; filename="{filename}"'})


async def upload(request: web.Request):
    if not ensure_authorized(request):
        return web.Response(status=403, text='Unauthorized')

    reader = await request.multipart()
    relative_path = None
    file_field = None

    while True:
        part = await reader.next()
        if part is None:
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

    save_path = resolve_shared_path(relative_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path = ensure_unique_path(save_path)

    bytes_written = 0
    temp_file = None
    temp_path = None
    try:
        temp_file = tempfile.NamedTemporaryFile(delete=False, dir=save_path.parent, prefix='.upload-', suffix='.part')
        temp_path = pathlib.Path(temp_file.name)
        while True:
            chunk = await file_field.read_chunk(size=STREAM_CHUNK_SIZE)
            if not chunk:
                break
            temp_file.write(chunk)
            bytes_written += len(chunk)
        temp_file.flush()
        temp_file.close()
        temp_file = None
        temp_path.replace(save_path)
    except Exception as exc:
        if temp_file is not None:
            temp_file.close()
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
        return web.Response(status=500, text=f'Error saving file: {exc}')

    return web.json_response({'status': 'ok', 'file': build_file_entry(save_path), 'size': bytes_written})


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

    payload = await request.json()
    items = payload.get('items') or []
    if not items:
        raise web.HTTPBadRequest(text='No items selected')

    safe_items = []
    for item in items:
        relative_path = sanitize_relative_path(item)
        source = resolve_shared_path(relative_path)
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

    asyncio.create_task(cleanup_later(zip_path))
    return web.json_response({'url': f"/downloads/temp/{quote(zip_path.name)}", 'name': 'negan-transfer-bundle.zip'})
