# ابزارهای مشترک فایل: مسیرها، دسته‌بندی و ساخت ورودی فایل.
import pathlib
from datetime import datetime
from urllib.parse import quote

from aiohttp import web

from .auth import is_authorized
from .config import SHARED_DIR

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

