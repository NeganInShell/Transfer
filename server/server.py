# راه‌اندازی سرور: میدل‌ورها، آزادسازی پورت و ساخت اپلیکیشن.
import asyncio
import signal
import ssl
import subprocess
from contextlib import suppress

from aiohttp import web

from .config import APP_AUTHOR, HOST, HTTPS_PORT, MAX_UPLOAD_SIZE, SSL_CERT_FILE, SSL_KEY_FILE, WEB_DIR
from .handler import (
    check_duplicate,
    clear_device_history,
    create_folder,
    create_share_link,
    delete_file,
    download,
    download_temp_zip,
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
from .network import get_local_ip
from .qr import create_and_show_qr
from .routes import (
    auth_status_handler,
    ca_download_handler,
    chat_clear_handler,
    chat_messages_handler,
    chat_read_handler,
    chat_send_handler,
    clients_handler,
    csrf_handler,
    disconnect_handler,
    hardware_handler,
    info_handler,
    login_handler,
    peers_handler,
    protect,
    qr_handler,
    register_client_handler,
    root_handler,
    set_password_handler,
    settings_handler,
    speed_test_handler,
    speed_upload_test_handler,
    sync_start_handler,
    sync_status_handler,
    sync_stop_handler,
)
from .routes_health import health_handler
from .routes_helpers import _current_port, _current_server_name, _safe_print
from .security import create_csrf_middleware, create_rate_limit_middleware
from .state import DISCOVERY
from .websocket import websocket_handler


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
    """Never kill another process for a port. Starting on an occupied
    port fails visibly instead of terminating unrelated processes."""
    if _port_in_use(port):
        raise RuntimeError(f'Port {port} is already in use')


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
    app.router.add_get(r'/downloads/temp/{name:.*}', protect(download_temp_zip))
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
