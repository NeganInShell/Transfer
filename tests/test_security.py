"""Tests for security: CSRF, rate limiting, auth."""
import tempfile
import time
from pathlib import Path

import pytest

from server.auth import create_session, get_session_device_folder, is_authorized
from server.security import (
    CSRF_TOKEN_EXPIRY,
    check_rate_limit,
    csrf_tokens,
    generate_csrf_token,
    rate_limit_store,
    validate_csrf_token,
)
from server.utils import safe_join_path


def test_create_session():
    token = create_session()
    assert token is not None
    assert len(token) > 10
    assert is_authorized(token)


def test_is_authorized_expired():
    from server.auth import sessions
    token = create_session()
    sessions[token]['created'] = time.time() - 7200
    assert not is_authorized(token)


def test_get_device_folder():
    token = create_session()
    folder = get_session_device_folder(token)
    assert folder is not None
    assert len(folder) > 0


def test_clear_password_hash():
    from server.auth import clear_password_hash, is_password_set, save_password_hash
    save_password_hash('recover123')
    assert is_password_set()
    assert clear_password_hash()
    assert not is_password_set()
    assert clear_password_hash() is False


def test_csrf_token_generation():
    token = generate_csrf_token('session123')
    assert len(token) > 10
    assert validate_csrf_token(token, 'session123')
    assert not validate_csrf_token(token, 'other-session')


def test_csrf_token_expiry():
    token = generate_csrf_token('session123')
    csrf_tokens[token] = ('session123', time.time() - CSRF_TOKEN_EXPIRY - 1)
    assert not validate_csrf_token(token, 'session123')
    assert token not in csrf_tokens


def test_csrf_invalid_token():
    assert not validate_csrf_token('nonexistent-token')
    assert not validate_csrf_token('')
    assert not validate_csrf_token(None)


def test_rate_limit():
    import server.security as sec
    rate_limit_store.clear()
    sec._last_cleanup = time.time() + 999999
    for _ in range(100):
        result = check_rate_limit('test-ip-rl')
    result = check_rate_limit('test-ip-rl')
    assert not result


def test_rate_limit_different_ips():
    import server.security as sec
    rate_limit_store.clear()
    sec._last_cleanup = time.time() + 999999
    for _ in range(100):
        check_rate_limit('ip-1')
    assert not check_rate_limit('ip-1')
    assert check_rate_limit('ip-2')


def test_safe_join_path_valid():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        result = safe_join_path(base, 'subdir/file.txt')
        assert result is not None
        assert str(result).startswith(str(base.resolve()))


def test_safe_join_path_traversal():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        result = safe_join_path(base, '../../../etc/passwd')
        assert result is None


def test_safe_join_path_dotdot():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        result = safe_join_path(base, '../../secret')
        assert result is None


@pytest.mark.asyncio
async def test_csrf_middleware_blocks_post_without_token(aiohttp_client, auth_cookie):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/create-folder', json={'name': 'test'})
    assert resp.status == 403
    text = await resp.text()
    assert 'CSRF' in text


@pytest.mark.asyncio
async def test_csrf_middleware_blocks_post_with_invalid_token(aiohttp_client, auth_cookie):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/create-folder', json={'name': 'test'},
                                      headers={'X-CSRF-Token': 'invalid-token-value'})
    assert resp.status == 403


@pytest.mark.asyncio
async def test_csrf_middleware_allows_post_with_valid_token(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/create-folder', json={'name': 'csrf_test_folder'},
                                      headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['status'] == 'ok'


@pytest.mark.asyncio
async def test_csrf_middleware_allows_get_without_token(aiohttp_client):
    resp = await aiohttp_client.get('/health')
    assert resp.status == 200


@pytest.mark.asyncio
async def test_csrf_middleware_allows_settings_get(aiohttp_client, authenticated_client):
    resp = await authenticated_client.get('/api/settings')
    assert resp.status == 200


@pytest.mark.asyncio
async def test_csrf_middleware_blocks_settings_post_without_token(aiohttp_client, authenticated_client):
    resp = await authenticated_client.post('/api/settings', json={'serverName': 'Hacked'})
    assert resp.status == 403


@pytest.mark.asyncio
async def test_csrf_middleware_allows_settings_post_with_token(aiohttp_client, authenticated_client):
    resp = await authenticated_client.post('/api/settings', json={'serverName': 'Safe'},
                                           headers={'X-CSRF-Token': authenticated_client.csrf_token})
    assert resp.status == 200


@pytest.mark.asyncio
async def test_auth_status_no_password(aiohttp_client):
    resp = await aiohttp_client.get('/api/auth/status')
    assert resp.status == 200
    data = await resp.json()
    assert data['passwordRequired'] is False


@pytest.mark.asyncio
async def test_set_password(aiohttp_client):
    resp = await aiohttp_client.post('/api/auth/set-password', json={'password': 'mypass123'})
    assert resp.status == 200
    data = await resp.json()
    assert data['status'] == 'ok'
    assert 'session' in resp.cookies


@pytest.mark.asyncio
async def test_set_password_too_short(aiohttp_client):
    resp = await aiohttp_client.post('/api/auth/set-password', json={'password': 'ab'})
    assert resp.status == 400


@pytest.mark.asyncio
async def test_set_password_already_set(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'pass1234'})
    resp = await aiohttp_client.post('/api/auth/set-password', json={'password': 'other1234'})
    assert resp.status == 400


@pytest.mark.asyncio
async def test_login_success(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'correct'})
    resp = await aiohttp_client.post('/api/auth/login', json={'password': 'correct'})
    assert resp.status == 200


@pytest.mark.asyncio
async def test_login_wrong_password(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'correct'})
    resp = await aiohttp_client.post('/api/auth/login', json={'password': 'wrong'})
    assert resp.status == 401


@pytest.mark.asyncio
async def test_login_lockout(aiohttp_client):
    # Correct password must succeed even after failed attempts; only
    # wrong attempts are throttled (429) once the lockout threshold is hit.
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'correct'})
    for _ in range(5):
        await aiohttp_client.post('/api/auth/login', json={'password': 'wrong'})
    resp = await aiohttp_client.post('/api/auth/login', json={'password': 'correct'})
    assert resp.status == 200


@pytest.mark.asyncio
async def test_login_lockout_wrong_password(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'correct'})
    for _ in range(5):
        await aiohttp_client.post('/api/auth/login', json={'password': 'wrong'})
    resp = await aiohttp_client.post('/api/auth/login', json={'password': 'wrong'})
    assert resp.status == 429


@pytest.mark.asyncio
async def test_auth_status_with_password(aiohttp_client):
    resp = await aiohttp_client.post('/api/auth/set-password', json={'password': 'testpass'})
    assert resp.status == 200
    status_resp = await aiohttp_client.get('/api/auth/status')
    data = await status_resp.json()
    assert data['passwordRequired'] is True
    assert data['sessionValid'] is True


@pytest.mark.asyncio
async def test_auth_status_with_valid_session(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'testpass'})
    login_resp = await aiohttp_client.post('/api/auth/login', json={'password': 'testpass'})
    assert login_resp.status == 200
    session_cookie = None
    for cookie in aiohttp_client.session.cookie_jar:
        if cookie.key == 'session':
            session_cookie = cookie.value
            break
    assert session_cookie is not None
    aiohttp_client.session.cookie_jar.update_cookies({'session': session_cookie})
    resp = await aiohttp_client.get('/api/auth/status')
    data = await resp.json()
    assert data['passwordRequired'] is True
    assert data['sessionValid'] is True


@pytest.mark.asyncio
async def test_root_no_password_serves_page(aiohttp_client):
    resp = await aiohttp_client.get('/')
    assert resp.status == 200
    content = await resp.text()
    assert 'Transfer' in content


@pytest.mark.asyncio
async def test_root_with_password_no_session_serves_page(aiohttp_client):
    await aiohttp_client.post('/api/auth/set-password', json={'password': 'testpass'})
    resp = await aiohttp_client.get('/')
    assert resp.status == 200


@pytest.mark.asyncio
async def test_csrf_exempt_auth_endpoints(aiohttp_client):
    resp = await aiohttp_client.post('/api/auth/set-password', json={'password': 'newpass1234'})
    assert resp.status == 200

