import asyncio
from functools import wraps

from aiohttp import web

from .auth import create_session, is_authorized
from .config import APP_AUTHOR, APP_NAME, APP_TAGLINE, HOST, PORT, WEB_DIR, ZIP_DIR
from .handler import download, download_zip, list_files, upload
from .network import get_local_ip
from .qr import build_qr_svg, create_and_show_qr
from .services.clients import ClientRegistry
from .services.discovery import DiscoveryService
from .services.settings_store import SettingsStore

SETTINGS = SettingsStore()
DISCOVERY = DiscoveryService(name_provider=lambda: SETTINGS.get().get('serverName', APP_NAME), port_provider=lambda: SETTINGS.get().get('preferredPort', PORT))
CLIENTS = ClientRegistry()


def protect(fn):
    @wraps(fn)
    async def wrapper(request: web.Request):
        token = request.cookies.get('session')
        if not token or not is_authorized(token):
            return web.Response(status=403, text='Unauthorized')
        return await fn(request)
    return wrapper


def attach_session_cookie(response: web.StreamResponse, token: str):
    response.set_cookie('session', token, httponly=True, samesite='Lax', path='/')


def _current_port():
    return SETTINGS.get().get('preferredPort', PORT)


def _current_server_name():
    return SETTINGS.get().get('serverName', APP_NAME)


def _current_language():
    return SETTINGS.get().get('defaultLanguage', 'fa')


async def root_handler(request: web.Request):
    token = request.cookies.get('session')
    if not token or not is_authorized(token):
        token = create_session()
    response = web.FileResponse(WEB_DIR / 'index.html')
    attach_session_cookie(response, token)
    return response


async def info_handler(request: web.Request):
    ip = get_local_ip()
    scheme = request.scheme or 'http'
    host = request.host
    manual_url = f'http://{ip}:{_current_port()}'
    session_token = request.cookies.get('session')
    client = CLIENTS.get(session_token) if session_token else None
    return web.json_response(
        {
            'appName': _current_server_name(),
            'author': APP_AUTHOR,
            'tagline': APP_TAGLINE,
            'serverUrl': f'{scheme}://{host}',
            'manualUrl': manual_url,
            'host': host,
            'ip': ip,
            'port': _current_port(),
            'supportsDesktop': True,
            'message': 'Open this link on phone, laptop, or another computer on the same Wi-Fi/LAN.',
            'settings': SETTINGS.get(),
            'client': client,
        }
    )


async def qr_handler(request: web.Request):
    ip = get_local_ip()
    manual_url = f'http://{ip}:{_current_port()}'
    return web.Response(text=build_qr_svg(manual_url), content_type='image/svg+xml')


async def peers_handler(request: web.Request):
    return web.json_response({'peers': DISCOVERY.get_peers()})


@protect
async def clients_handler(request: web.Request):
    return web.json_response({'clients': CLIENTS.list_clients()})


@protect
async def register_client_handler(request: web.Request):
    payload = await request.json()
    session_token = request.cookies.get('session')
    client = CLIENTS.register(session_token, payload, request.headers.get('User-Agent', ''))
    return web.json_response({'client': client})


@protect
async def settings_handler(request: web.Request):
    if request.method == 'GET':
        return web.json_response({'settings': SETTINGS.get()})

    payload = await request.json()
    updates = {}
    if 'serverName' in payload:
        updates['serverName'] = str(payload['serverName']).strip() or APP_NAME
    if 'defaultLanguage' in payload:
        updates['defaultLanguage'] = 'fa' if str(payload['defaultLanguage']).lower().startswith('fa') else 'en'
    if 'refreshInterval' in payload:
        updates['refreshInterval'] = max(2000, min(30000, int(payload['refreshInterval'])))
    restart_required = False
    requested_port = payload.get('preferredPort')
    if requested_port is not None:
        requested_port = int(requested_port)
        updates['preferredPort'] = max(1024, min(65535, requested_port))
        restart_required = updates['preferredPort'] != _current_port()

    settings = SETTINGS.update(updates) if updates else SETTINGS.get()
    return web.json_response({'settings': settings, 'restartRequired': restart_required})


async def disconnect_handler(request: web.Request):
    response = web.json_response({'status': 'disconnected'})
    response.del_cookie('session', path='/')
    return response


async def health_handler(request: web.Request):
    return web.json_response({'status': 'ok', 'app': _current_server_name(), 'author': APP_AUTHOR})


async def start_server():
    DISCOVERY.start()
    app = web.Application(client_max_size=0)
    app.router.add_get('/', root_handler)
    app.router.add_get('/health', health_handler)
    app.router.add_get('/api/info', info_handler)
    app.router.add_get('/api/qr', qr_handler)
    app.router.add_get('/api/peers', peers_handler)
    app.router.add_get('/api/clients', clients_handler)
    app.router.add_route('*', '/api/settings', settings_handler)
    app.router.add_post('/api/register-client', register_client_handler)
    app.router.add_post('/disconnect', disconnect_handler)
    app.router.add_get('/files', protect(list_files))
    app.router.add_post('/upload', protect(upload))
    app.router.add_get(r'/download/{name:.*}', protect(download))
    app.router.add_post('/download-zip', protect(download_zip))
    app.router.add_static('/downloads/temp', ZIP_DIR, follow_symlinks=True)
    app.router.add_static('/', WEB_DIR, follow_symlinks=True)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, HOST, _current_port())
    await site.start()

    ip = get_local_ip()
    manual_url = f'http://{ip}:{_current_port()}'
    print('\n' + '=' * 50)
    print(f'{_current_server_name()} by {APP_AUTHOR} is ready')
    print(f'LAN URL: {manual_url}')
    print('Works on phone, tablet, laptop, and desktop browsers on the same network.')
    print('=' * 50 + '\n')
    create_and_show_qr(manual_url)
    print('\nShare the LAN URL above or use the in-page QR code.')

    try:
        await asyncio.Event().wait()
    finally:
        DISCOVERY.stop()
        await runner.cleanup()


def start():
    asyncio.run(start_server())


if __name__ == '__main__':
    start()
