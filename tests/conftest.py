import os
import sys

import pytest
import pytest_asyncio
from aiohttp import web

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server.config import SHARED_DIR, TEMP_DIR, WEB_DIR


@pytest.fixture(autouse=True)
def cleanup_test_dirs():
    """Ensure test directories exist and clean up only what tests created.

    Pre-existing files under SHARED_DIR/TEMP_DIR (e.g. real user uploads)
    and a pre-existing AUTH_FILE are preserved: they are snapshotted before
    the test and restored/left untouched afterwards, instead of being
    deleted wholesale.
    """
    import shutil

    from server.config import AUTH_FILE

    SHARED_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    def _snapshot(root):
        if not root.exists():
            return set()
        return {p.relative_to(root) for p in root.rglob('*') if p != root}

    shared_before = _snapshot(SHARED_DIR)
    temp_before = _snapshot(TEMP_DIR)
    auth_bytes = AUTH_FILE.read_bytes() if AUTH_FILE.exists() else None
    if AUTH_FILE.exists():
        AUTH_FILE.unlink()

    yield

    for root, before in ((SHARED_DIR, shared_before), (TEMP_DIR, temp_before)):
        if not root.exists():
            continue
        # Deepest first so files are removed before their parent directories.
        new_items = sorted(
            (p for p in root.rglob('*') if p.relative_to(root) not in before),
            key=lambda p: len(p.parts), reverse=True,
        )
        for item in new_items:
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)

    if auth_bytes is not None:
        AUTH_FILE.write_bytes(auth_bytes)
    elif AUTH_FILE.exists():
        AUTH_FILE.unlink()


@pytest_asyncio.fixture
async def aiohttp_client():
    from aiohttp.test_utils import TestClient, TestServer

    SHARED_DIR.mkdir(parents=True, exist_ok=True)

    from server.security import create_csrf_middleware, csrf_tokens, rate_limit_store
    csrf_tokens.clear()
    rate_limit_store.clear()

    import server.auth as auth_mod
    auth_mod._login_attempts.clear()

    app = web.Application(middlewares=[create_csrf_middleware()], client_max_size=1024 * 1024)

    from server.main import (
        auth_status_handler,
        ca_download_handler,
        chat_clear_handler,
        chat_messages_handler,
        chat_read_handler,
        chat_send_handler,
        check_duplicate,
        clear_device_history,
        clients_handler,
        create_folder,
        create_share_link,
        csrf_handler,
        delete_file,
        disconnect_handler,
        download,
        download_zip,
        hardware_handler,
        health_handler,
        info_handler,
        list_files,
        login_handler,
        peers_handler,
        protect,
        qr_handler,
        register_client_handler,
        rename_file,
        root_handler,
        set_password_handler,
        settings_handler,
        speed_test_handler,
        speed_upload_test_handler,
        storage_info,
        sync_start_handler,
        sync_status_handler,
        sync_stop_handler,
        upload,
        upload_cancel,
        upload_chunk,
        upload_complete,
        upload_init,
        upload_status,
    )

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
    app.router.add_post('/api/sync/start', protect(sync_start_handler))
    app.router.add_post('/api/sync/stop', protect(sync_stop_handler))
    app.router.add_get('/api/sync/status', protect(sync_status_handler))
    app.router.add_post('/api/chat/send', protect(chat_send_handler))
    app.router.add_get('/api/chat/messages', protect(chat_messages_handler))
    app.router.add_post('/api/chat/read', protect(chat_read_handler))
    app.router.add_post('/api/chat/clear', protect(chat_clear_handler))
    app.router.add_post('/api/speed-test', protect(speed_test_handler))
    app.router.add_get('/api/speed-download', protect(speed_upload_test_handler))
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
    app.router.add_get(r'/download/{name:.*}', protect(download))
    app.router.add_post('/download-zip', protect(download_zip))
    app.router.add_static('/', WEB_DIR)

    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    yield client
    await client.close()


@pytest.fixture
def auth_cookie():
    """Create a valid session cookie for authenticated requests."""
    from server.auth import create_session
    return create_session()


@pytest.fixture
def csrf_token(auth_cookie):
    """Create a CSRF token bound to the session cookie used by the test."""
    from server.security import generate_csrf_token
    return generate_csrf_token(auth_cookie)


@pytest.fixture
def server_password():
    """Set a server password and return it."""
    from server.auth import save_password_hash
    save_password_hash('testpass123')
    return 'testpass123'


@pytest_asyncio.fixture
async def authenticated_client(aiohttp_client, auth_cookie):
    """Client with a valid session cookie pre-set."""
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.get('/api/csrf')
    data = await resp.json()
    aiohttp_client.csrf_token = data.get('csrfToken', '')
    return aiohttp_client


@pytest_asyncio.fixture
async def registered_client(authenticated_client):
    """Client that has been registered with a device name."""
    await authenticated_client.post('/api/register-client', json={
        'deviceName': 'Test Device',
        'platform': 'Linux',
        'browser': 'TestBrowser',
        'model': '',
        'mobile': False,
    }, headers={'X-CSRF-Token': authenticated_client.csrf_token})
    return authenticated_client
