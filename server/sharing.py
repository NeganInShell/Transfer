# لینک‌های اشتراک‌گذاری فایل.
import pathlib
import secrets
import time

from aiohttp import web

from .auth import get_session_device_folder
from .config import MAX_SHARE_LINKS
from .file_utils import FILES_DIR, ensure_authorized, get_session_token, resolve_shared_path, sanitize_relative_path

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
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    file_path = payload.get('path')
    try:
        expires_hours = min(int(payload.get('expiresHours', 24)), 168)
    except (TypeError, ValueError):
        return web.Response(status=400, text='Invalid expiresHours')
    if expires_hours <= 0:
        return web.Response(status=400, text='Invalid expiresHours')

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

