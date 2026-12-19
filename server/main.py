import asyncio
import os
import re
import signal
import ssl
import subprocess
import time
from contextlib import suppress
from functools import wraps

from aiohttp import web

from .auth import (
    check_login_lockout,
    clear_login_failures,
    create_session,
    is_authorized,
    is_password_set,
    load_password_hash,
    record_login_failure,
    save_password_hash,
    verify_password,
)
from .config import (
    APP_AUTHOR,
    APP_NAME,
    APP_TAGLINE,
    CERT_DIR,
    HOST,
    HTTPS_PORT,
    MAX_UPLOAD_SIZE,
    PORT,
    SSL_CERT_FILE,
    SSL_KEY_FILE,
    WEB_DIR,
    ZIP_DIR,
)
from .handler import (
    check_duplicate,
    clear_device_history,
    create_folder,
    create_share_link,
    delete_file,
    download,
    download_zip,
    list_files,
    rename_file,
    shared_download,
    storage_info,
    upload,
    upload_cancel,
    upload_chunk,
    upload_complete,
    upload_init,
    upload_status,
)
from .hardware import get_full_hardware_info
from .network import get_local_ip
from .qr import build_qr_svg, create_and_show_qr
from .security import create_csrf_middleware, create_rate_limit_middleware, generate_csrf_token
from .services.chat import clear_messages, get_messages, get_unread_count, mark_read, send_message
from .services.clients import ClientRegistry
from .services.discovery import DiscoveryService
from .services.settings_store import SettingsStore
from .services.sync import get_sync_status, start_sync, stop_sync
from .websocket import websocket_handler, ws_manager

SETTINGS = SettingsStore()
CLIENTS = ClientRegistry()

_settings_cache = {'serverName': APP_NAME, 'preferredPort': PORT}


def _safe_print(*args, **kwargs):
    with suppress(Exception):
        print(*args, **kwargs)


def _sync_name_provider():
    return _settings_cache['serverName']


def _sync_port_provider():
    return _settings_cache['preferredPort']


DISCOVERY = DiscoveryService(name_provider=_sync_name_provider, port_provider=_sync_port_provider)


def protect(fn):
    @wraps(fn)
    async def wrapper(request: web.Request):
        token = request.cookies.get('session')
        if not token or not is_authorized(token):
            return web.Response(status=403, text='Unauthorized')
        return await fn(request)
    return wrapper


def attach_session_cookie(response: web.StreamResponse, token: str, max_age: int | None = None):
    response.set_cookie(
        'session',
        token,
        max_age=max_age,
        httponly=True,
        samesite='Lax',
        path='/',
    )


async def _current_port():
    s = await SETTINGS.get()
    return s.get('preferredPort', PORT)


async def _current_server_name():
    s = await SETTINGS.get()
    return s.get('serverName', APP_NAME)


async def _current_language():
    s = await SETTINGS.get()
    return s.get('defaultLanguage', 'fa')


async def root_handler(request: web.Request):
    token = request.cookies.get('session')
    if not token or not is_authorized(token):
        token = create_session()
    response = web.FileResponse(WEB_DIR / 'index.html')
    attach_session_cookie(response, token, max_age=30 * 24 * 3600)
    return response


async def info_handler(request: web.Request):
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
    ip = get_local_ip()
    use_https = SSL_CERT_FILE.exists() and SSL_KEY_FILE.exists()
    if use_https:
        manual_url = f'https://{ip}:{HTTPS_PORT}'
    else:
        manual_url = f'http://{ip}:{await _current_port()}'
    return web.Response(text=build_qr_svg(manual_url), content_type='image/svg+xml')


async def peers_handler(request: web.Request):
    return web.json_response({'peers': DISCOVERY.get_peers()})


@protect
async def clients_handler(request: web.Request):
    return web.json_response({'clients': await CLIENTS.list_clients()})


@protect
async def register_client_handler(request: web.Request):
    payload = await request.json()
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
    updates = {}
    if 'serverName' in payload:
        updates['serverName'] = str(payload['serverName']).strip() or APP_NAME
    if 'defaultLanguage' in payload:
        updates['defaultLanguage'] = 'fa' if str(payload['defaultLanguage']).lower().startswith('fa') else 'en'
    if 'refreshInterval' in payload:
        updates['refreshInterval'] = max(2000, min(30000, int(payload['refreshInterval'])))
    if 'uploadSpeedLimit' in payload:
        updates['uploadSpeedLimit'] = max(0, min(1000, int(payload['uploadSpeedLimit'])))
    if 'downloadSpeedLimit' in payload:
        updates['downloadSpeedLimit'] = max(0, min(1000, int(payload['downloadSpeedLimit'])))
    restart_required = False
    requested_port = payload.get('preferredPort')
    if requested_port is not None:
        requested_port = int(requested_port)
        updates['preferredPort'] = max(1024, min(65535, requested_port))
        current_port = await _current_port()
        restart_required = updates['preferredPort'] != current_port

    if updates:
        settings = await SETTINGS.update(updates)
    else:
        settings = await SETTINGS.get()
    return web.json_response({'settings': settings, 'restartRequired': restart_required})


async def disconnect_handler(request: web.Request):
    response = web.json_response({'status': 'disconnected'})
    response.del_cookie('session', path='/')
    return response


async def health_handler(request: web.Request):
    return web.json_response({'status': 'ok', 'app': await _current_server_name(), 'author': APP_AUTHOR})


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
    client_ip = request.remote or 'unknown'
    if check_login_lockout(client_ip):
        return web.json_response({'status': 'error', 'message': 'Too many attempts. Try again later.'}, status=429)

    payload = await request.json()
    password = payload.get('password', '')
    if not password or len(password) < 4:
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
    if check_login_lockout(client_ip):
        return web.json_response({'status': 'error', 'message': 'Too many attempts. Try again later.'}, status=429)

    password_hash = load_password_hash()
    if not password_hash:
        return web.json_response({'status': 'error', 'message': 'No password set.'}, status=400)

    payload = await request.json()
    password = payload.get('password', '')

    if not verify_password(password, password_hash):
        record_login_failure(client_ip)
        return web.json_response({'status': 'error', 'message': 'Invalid password.'}, status=401)

    clear_login_failures(client_ip)
    token = create_session(long_lived=True)
    response = web.json_response({'status': 'ok'})
    attach_session_cookie(response, token, max_age=30 * 24 * 3600)
    return response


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
    ca_file = CERT_DIR / 'rootCA.pem'
    if not ca_file.exists():
        raise web.HTTPNotFound(text='CA certificate not found')
    return web.FileResponse(ca_file, headers={
        'Content-Disposition': 'attachment; filename="NeganTransfer-RootCA.pem"'
    })


@protect
async def sync_start_handler(request: web.Request):
    payload = await request.json()
    local_path = payload.get('localPath')
    remote_url = payload.get('remoteUrl', f"http://localhost:{await _current_port()}")
    interval = int(payload.get('interval', 30))
    sync_id = f"sync-{int(time.time())}"
    result = await start_sync(sync_id, local_path, remote_url, interval)
    return web.json_response(result)


@protect
async def sync_stop_handler(request: web.Request):
    payload = await request.json()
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


def create_cache_control_middleware():
    """Prevent browsers from caching HTML/JS/CSS.

    A stale cached app.js is the most common cause of the page getting
    "stuck" on mobile (the debug boot overlay never advances). Always serve
    these assets fresh so updates are picked up immediately.
    """
    exempt_prefixes = ('/downloads/',)

    @web.middleware
    async def middleware(request: web.Request, handler):
        response = await handler(request)
        if request.path.startswith(exempt_prefixes):
            return response
        response.headers['Cache-Control'] = 'no-store'
        response.headers.pop('ETag', None)
        response.headers.pop('Last-Modified', None)
        return response

    return middleware


def create_request_log_middleware():
    @web.middleware
    async def middleware(request: web.Request, handler):
        method = request.method
        path = request.path
        try:
            response = await handler(request)
            _safe_print(f'[REQ] {method} {path} → {response.status}')
            return response
        except Exception as e:
            _safe_print(f'[REQ] {method} {path} → ERROR: {e}')
            raise
    return middleware


def _port_in_use(port: int) -> bool:
    try:
        out = subprocess.run(['ss', '-ltn'], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return f':{port} ' in out or f':{port}\n' in out


def _free_port(port: int) -> None:
    """Kill any process (other than ourselves) holding the given port so a
    fresh start never fails with 'address already in use'."""
    if not _port_in_use(port):
        return
    try:
        out = subprocess.run(['ss', '-ltnp'], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return
    self_pid = os.getpid()
    for line in out.splitlines():
        if f':{port}' not in line:
            continue
        match = re.search(r'pid=(\d+)', line)
        if not match:
            continue
        pid = int(match.group(1))
        if pid == self_pid:
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            continue
    for _ in range(25):
        if not _port_in_use(port):
            return
        time.sleep(0.2)
    for line in out.splitlines():
        if f':{port}' not in line:
            continue
        match = re.search(r'pid=(\d+)', line)
        if not match:
            continue
        pid = int(match.group(1))
        if pid == self_pid:
            continue
        with suppress(OSError):
            os.kill(pid, signal.SIGKILL)


async def start_server():
    DISCOVERY.start()
    app = web.Application(middlewares=[create_rate_limit_middleware(), create_csrf_middleware(), create_cache_control_middleware(), create_request_log_middleware()], client_max_size=MAX_UPLOAD_SIZE)
    app.router.add_get('/', root_handler)
    app.router.add_get('/health', health_handler)
    app.router.add_get('/api/auth/status', auth_status_handler)
    app.router.add_post('/api/auth/set-password', set_password_handler)
    app.router.add_post('/api/auth/login', login_handler)
    app.router.add_get('/api/info', info_handler)
    app.router.add_get('/api/qr', qr_handler)
    app.router.add_get('/api/peers', peers_handler)
    app.router.add_get('/api/clients', clients_handler)
    app.router.add_route('*', '/api/settings', settings_handler)
    app.router.add_post('/api/register-client', register_client_handler)
    app.router.add_post('/disconnect', disconnect_handler)
    app.router.add_get('/api/csrf', csrf_handler)
    app.router.add_get('/api/hardware', hardware_handler)
    app.router.add_get('/api/ca-download', ca_download_handler)
    app.router.add_get('/ws', websocket_handler)
    app.router.add_get('/files', protect(list_files))
    app.router.add_post('/upload', protect(upload))
    app.router.add_post('/upload/init', protect(upload_init))
    app.router.add_post('/upload/chunk', protect(upload_chunk))
    app.router.add_post('/upload/complete', protect(upload_complete))
    app.router.add_post('/upload/cancel', protect(upload_cancel))
    app.router.add_post('/upload/status', protect(upload_status))
    app.router.add_post('/clear-history', protect(clear_device_history))
    app.router.add_post('/delete-file', protect(delete_file))
    app.router.add_post('/rename-file', protect(rename_file))
    app.router.add_post('/create-folder', protect(create_folder))
    app.router.add_post('/share-link', protect(create_share_link))
    app.router.add_post('/check-duplicate', protect(check_duplicate))
    app.router.add_get('/api/storage', protect(storage_info))
    app.router.add_post('/api/sync/start', protect(sync_start_handler))
    app.router.add_post('/api/sync/stop', protect(sync_stop_handler))
    app.router.add_get('/api/sync/status', protect(sync_status_handler))
    app.router.add_post('/api/chat/send', protect(chat_send_handler))
    app.router.add_get('/api/chat/messages', protect(chat_messages_handler))
    app.router.add_post('/api/chat/read', protect(chat_read_handler))
    app.router.add_post('/api/chat/clear', protect(chat_clear_handler))
    app.router.add_post('/api/speed-test', protect(speed_test_handler))
    app.router.add_get('/api/speed-download', protect(speed_upload_test_handler))
    app.router.add_get(r'/s/{token}', shared_download)
    app.router.add_get(r'/download/{name:.*}', protect(download))
    app.router.add_post('/download-zip', protect(download_zip))
    app.router.add_static('/downloads/temp', ZIP_DIR)
    app.router.add_static('/', WEB_DIR)

    runner = web.AppRunner(app)
    await runner.setup()

    ip = get_local_ip()
    port = await _current_port()
    use_https = SSL_CERT_FILE.exists() and SSL_KEY_FILE.exists()

    _free_port(port)
    _free_port(HTTPS_PORT)

    site_http = web.TCPSite(runner, HOST, port)
    await site_http.start()

    if use_https:
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(str(SSL_CERT_FILE), str(SSL_KEY_FILE))
        site_https = web.TCPSite(runner, HOST, HTTPS_PORT, ssl_context=ssl_context)
        await site_https.start()
        manual_url = f'https://{ip}:{HTTPS_PORT}'
    else:
        manual_url = f'http://{ip}:{port}'

    print('\n' + '=' * 50)
    server_name = await _current_server_name()
    print(f'{server_name} by {APP_AUTHOR} is ready')
    print(f'HTTP:  http://{ip}:{port}')
    if use_https:
        print(f'HTTPS: https://{ip}:{HTTPS_PORT}')
    print('Works on phone, tablet, laptop, and desktop browsers on the same network.')
    print('=' * 50 + '\n')
    create_and_show_qr(manual_url)
    print('\nShare the LAN URL above or use the in-page QR code.')
    print("Press Ctrl+C to stop the server.\n")

    stop_event = asyncio.Event()
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError, RuntimeError):
            loop.add_signal_handler(sig, stop_event.set)

    try:
        await stop_event.wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        server_name = await _current_server_name()
        print('\nShutting down…')
        with suppress(Exception):
            DISCOVERY.stop()
        with suppress(Exception):
            await runner.cleanup()
        print('\n' + '=' * 50)
        print(f'  Goodbye! {server_name} stopped. See you next time.')
        print('=' * 50 + '\n')


def start():
    with suppress(KeyboardInterrupt):
        asyncio.run(start_server())


if __name__ == '__main__':
    start()
