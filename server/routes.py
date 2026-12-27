# هاندرهای HTTP سرور: ریشه، اطلاعات، احراز، تنظیمات، چت و تست سرعت.
import time

from aiohttp import web

from .auth import (
    check_login_lockout,
    clear_login_failures,
    create_session,
    is_authorized,
    is_password_set,
    load_password_hash,
    record_login_failure,
    remove_session,
    save_password_hash,
    verify_password,
)
from .config import APP_AUTHOR, APP_NAME, APP_TAGLINE, CERT_DIR, HTTPS_PORT, SSL_CERT_FILE, SSL_KEY_FILE, WEB_DIR
from .hardware import get_full_hardware_info
from .network import get_local_ip
from .qr import build_qr_svg
from .routes_helpers import (
    _current_port,
    _current_server_name,
    attach_session_cookie,
    protect,
)
from .security import generate_csrf_token, invalidate_csrf_tokens_for_session
from .services.chat import clear_messages, get_messages, get_unread_count, mark_read, send_message
from .services.sync import get_sync_status, start_sync, stop_sync
from .state import CLIENTS, DISCOVERY, SETTINGS
from .websocket import ws_manager


async def root_handler(request: web.Request):
    token = request.cookies.get('session')
    if token and is_authorized(token):
        response = web.FileResponse(WEB_DIR / 'index.html')
        attach_session_cookie(response, token, max_age=30 * 24 * 3600)
        return response
    # When a password is set, only login/set-password may create a session.
    # Serving the login page must not grant API access to an unauthenticated
    # visitor (previously this created a fully authorized session for anyone).
    if is_password_set():
        return web.FileResponse(WEB_DIR / 'index.html')
    token = create_session()
    response = web.FileResponse(WEB_DIR / 'index.html')
    attach_session_cookie(response, token, max_age=30 * 24 * 3600)
    return response


async def info_handler(request: web.Request):
    if is_password_set() and not is_authorized(request.cookies.get('session') or ''):
        return web.Response(status=403, text='Unauthorized')
    ip = get_local_ip()
    scheme = request.scheme or 'http'
    host = request.host
    port = await _current_port()
    use_https = SSL_CERT_FILE.exists() and SSL_KEY_FILE.exists()
    if use_https:
        manual_url = f'https://{ip}:{HTTPS_PORT}'
    else:
        manual_url = f'http://{ip}:{port}'
    session_token = request.cookies.get('session')
    client = await CLIENTS.get(session_token) if session_token else None
    settings = await SETTINGS.get()
    return web.json_response(
        {
            'appName': await _current_server_name(),
            'author': APP_AUTHOR,
            'tagline': APP_TAGLINE,
            'serverUrl': f'{scheme}://{host}',
            'manualUrl': manual_url,
            'host': host,
            'ip': ip,
            'port': port,
            'httpsPort': HTTPS_PORT if use_https else None,
            'useHttps': use_https,
            'supportsDesktop': True,
            'message': 'Open this link on phone, laptop, or another computer on the same Wi-Fi/LAN.',
            'settings': settings,
            'client': client,
        }
    )


async def qr_handler(request: web.Request):
    if is_password_set() and not is_authorized(request.cookies.get('session') or ''):
        return web.Response(status=403, text='Unauthorized')
    ip = get_local_ip()
    use_https = SSL_CERT_FILE.exists() and SSL_KEY_FILE.exists()
    if use_https:
        manual_url = f'https://{ip}:{HTTPS_PORT}'
    else:
        manual_url = f'http://{ip}:{await _current_port()}'
    return web.Response(text=build_qr_svg(manual_url), content_type='image/svg+xml')


async def peers_handler(request: web.Request):
    if is_password_set() and not is_authorized(request.cookies.get('session') or ''):
        return web.Response(status=403, text='Unauthorized')
    return web.json_response({'peers': DISCOVERY.get_peers()})


@protect
async def clients_handler(request: web.Request):
    return web.json_response({'clients': await CLIENTS.list_clients()})


@protect
async def register_client_handler(request: web.Request):
    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    session_token = request.cookies.get('session')
    if session_token is None:
        return web.Response(status=403, text='Unauthorized')
    client = await CLIENTS.register(session_token, payload, request.headers.get('User-Agent', ''))
    return web.json_response({'client': client})


@protect
async def settings_handler(request: web.Request):
    if request.method == 'GET':
        return web.json_response({'settings': await SETTINGS.get()})

    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    updates = {}
    if 'serverName' in payload:
        if not isinstance(payload['serverName'], str) or len(payload['serverName']) > 64 or any(ord(c) < 32 for c in payload['serverName']):
            return web.Response(status=400, text='Invalid serverName')
        if payload['serverName'].strip():
            updates['serverName'] = payload['serverName'].strip()
        else:
            updates['serverName'] = APP_NAME
    if 'defaultLanguage' in payload:
        if payload['defaultLanguage'] not in ('fa', 'en'):
            return web.Response(status=400, text='Invalid defaultLanguage')
        updates['defaultLanguage'] = payload['defaultLanguage']
    for name, lo, hi in (('refreshInterval', 2000, 30000),
                         ('uploadSpeedLimit', 0, 1000),
                         ('downloadSpeedLimit', 0, 1000)):
        if name in payload:
            value = payload[name]
            if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
                return web.Response(status=400, text=f'Invalid {name}')
            updates[name] = value
    restart_required = False
    requested_port = payload.get('preferredPort')
    if requested_port is not None:
        if isinstance(requested_port, bool) or not isinstance(requested_port, int) or not 1024 <= requested_port <= 65535:
            return web.Response(status=400, text='Invalid preferredPort')
        updates['preferredPort'] = requested_port
        current_port = await _current_port()
        restart_required = updates['preferredPort'] != current_port

    if updates:
        settings = await SETTINGS.update(updates)
        from .state import _settings_cache
        _settings_cache['serverName'] = settings.get('serverName', APP_NAME)
        _settings_cache['preferredPort'] = settings.get('preferredPort', requested_port if requested_port is not None else 8000)
    else:
        settings = await SETTINGS.get()
    return web.json_response({'settings': settings, 'restartRequired': restart_required})


async def disconnect_handler(request: web.Request):
    token = request.cookies.get('session')
    if token:
        remove_session(token)
        invalidate_csrf_tokens_for_session(token)
    response = web.json_response({'status': 'disconnected'})
    response.del_cookie('session', path='/')
    return response


async def auth_status_handler(request: web.Request):
    password_required = is_password_set()
    session_valid = False
    if password_required:
        token = request.cookies.get('session')
        session_valid = token is not None and is_authorized(token)
    return web.json_response({
        'passwordRequired': password_required,
        'sessionValid': session_valid,
    })


async def set_password_handler(request: web.Request):
    # First-time setup must not be blocked by failed login attempts
    # (lockout is for login brute-force only).
    payload = await request.json()
    if not isinstance(payload, dict):
        return web.json_response({'status': 'error', 'message': 'Invalid JSON payload'}, status=400)
    password = payload.get('password', '')
    if not isinstance(password, str) or not password or len(password) < 4:
        return web.json_response({'status': 'error', 'message': 'Password must be at least 4 characters.'}, status=400)

    if is_password_set():
        return web.json_response({'status': 'error', 'message': 'Password already set. Use login.'}, status=400)

    save_password_hash(password)
    token = create_session(long_lived=True)
    response = web.json_response({'status': 'ok'})
    attach_session_cookie(response, token, max_age=30 * 24 * 3600)
    return response


async def login_handler(request: web.Request):
    client_ip = request.remote or 'unknown'
    password_hash = load_password_hash()
    if not password_hash:
        return web.json_response({'status': 'error', 'message': 'No password set.'}, status=400)

    payload = await request.json()
    if not isinstance(payload, dict):
        return web.json_response({'status': 'error', 'message': 'Invalid JSON payload'}, status=400)
    password = payload.get('password', '')
    if not isinstance(password, str):
        return web.json_response({'status': 'error', 'message': 'Invalid password.'}, status=401)

    # Verify first: a correct password must succeed even after failed attempts
    # (previously the lockout check ran first and rejected correct passwords
    # with 429). Only failed attempts are throttled.
    if verify_password(password, password_hash):
        clear_login_failures(client_ip)
        token = create_session(long_lived=True)
        response = web.json_response({'status': 'ok'})
        attach_session_cookie(response, token, max_age=30 * 24 * 3600)
        return response

    if check_login_lockout(client_ip):
        return web.json_response({'status': 'error', 'message': 'Too many attempts. Try again later.'}, status=429)
    record_login_failure(client_ip)
    return web.json_response({'status': 'error', 'message': 'Invalid password.'}, status=401)


async def csrf_handler(request: web.Request):
    token = request.cookies.get('session')
    if not token or not is_authorized(token):
        return web.Response(status=403, text='Unauthorized')
    csrf_token = generate_csrf_token(token)
    return web.json_response({'csrfToken': csrf_token})


@protect
async def hardware_handler(request: web.Request):
    return web.json_response(get_full_hardware_info())


async def ca_download_handler(request: web.Request):
    if is_password_set() and not is_authorized(request.cookies.get('session') or ''):
        return web.Response(status=403, text='Unauthorized')
    ca_file = CERT_DIR / 'rootCA.pem'
    if not ca_file.exists():
        raise web.HTTPNotFound(text='CA certificate not found')
    return web.FileResponse(ca_file, headers={
        'Content-Disposition': 'attachment; filename="NeganTransfer-RootCA.pem"'
    })


@protect
async def sync_start_handler(request: web.Request):
    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    if not isinstance(payload.get('localPath'), str):
        return web.Response(status=400, text='Invalid localPath')
    local_path = payload.get('localPath') or ''
    remote_url = payload.get('remoteUrl', f"http://localhost:{await _current_port()}")
    if not isinstance(remote_url, str) or not remote_url.startswith(('http://', 'https://')):
        return web.Response(status=400, text='Invalid remoteUrl')
    if isinstance(payload.get('interval', 30), bool) or not isinstance(payload.get('interval', 30), int):
        return web.Response(status=400, text='Invalid interval')
    try:
        interval = int(payload.get('interval', 30))
    except (TypeError, ValueError):
        return web.Response(status=400, text='Invalid interval')
    if interval <= 0:
        return web.Response(status=400, text='Invalid interval')
    sync_id = f"sync-{int(time.time())}"
    result = await start_sync(sync_id, local_path, remote_url, interval)
    return web.json_response(result)


@protect
async def sync_stop_handler(request: web.Request):
    payload = await request.json()
    if not isinstance(payload, dict):
        return web.Response(status=400, text='Invalid JSON payload')
    sync_id = payload.get('syncId')
    if not sync_id:
        return web.json_response({'status': 'error', 'message': 'Missing syncId'})
    result = await stop_sync(sync_id)
    return web.json_response(result)


@protect
async def sync_status_handler(request: web.Request):
    return web.json_response({'syncs': get_sync_status()})


@protect
async def chat_send_handler(request: web.Request):
    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('text', ''), str):
        return web.json_response({'status': 'error', 'message': 'Invalid payload'}, status=400)
    text = payload.get('text', '').strip()
    if not text:
        return web.json_response({'status': 'error', 'message': 'Empty message'})
    session_token = request.cookies.get('session')
    client = await CLIENTS.get(session_token) if session_token else None
    sender = client.get('deviceName', 'Unknown') if client else 'Unknown'
    msg = send_message(sender, sender, text)
    await ws_manager.broadcast({'type': 'chat_message', 'message': msg})
    return web.json_response({'status': 'ok', 'message': msg})


@protect
async def chat_messages_handler(request: web.Request):
    since = float(request.query.get('since', 0))
    msgs = get_messages(since=since)
    return web.json_response({'messages': msgs, 'unread': get_unread_count()})


@protect
async def chat_read_handler(request: web.Request):
    payload = await request.json()
    if not isinstance(payload, dict) or not isinstance(payload.get('ids', []), list):
        return web.Response(status=400, text='Invalid payload')
    mark_read(payload.get('ids', []))
    return web.json_response({'status': 'ok'})


@protect
async def chat_clear_handler(request: web.Request):
    clear_messages()
    await ws_manager.broadcast({'type': 'chat_cleared'})
    return web.json_response({'status': 'ok'})


@protect
async def speed_test_handler(request: web.Request):
    chunk_size = 1024 * 1024

    start_time = time.time()
    bytes_received = 0
    try:
        while True:
            chunk = await request.content.read(chunk_size)
            if not chunk:
                break
            bytes_received += len(chunk)
    except Exception:
        pass
    elapsed = time.time() - start_time
    speed = bytes_received / elapsed if elapsed > 0 else 0

    return web.json_response({
        'downloadBytes': bytes_received,
        'elapsedSeconds': round(elapsed, 3),
        'speedBytesPerSec': round(speed),
        'speedMbps': round(speed * 8 / 1_000_000, 2),
    })


@protect
async def speed_upload_test_handler(request: web.Request):
    try:
        size_mb = min(int(request.query.get('sizeMb', 10)), 100)
    except (TypeError, ValueError):
        size_mb = 10

    async def stream_data():
        chunk = b'x' * (1024 * 1024)
        remaining = size_mb
        while remaining > 0:
            yield chunk
            remaining -= 1

    chunk = b'x' * (1024 * 1024)
    response = web.StreamResponse(
        status=200,
        headers={
            'Content-Type': 'application/octet-stream',
            'Content-Length': str(size_mb * 1024 * 1024),
        },
    )
    await response.prepare(request)
    remaining = size_mb
    while remaining > 0:
        await response.write(chunk)
        remaining -= 1
    await response.write_eof()
    return response

