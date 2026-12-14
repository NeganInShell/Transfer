"""Tests for file operations: upload, download, delete, rename, create folder."""
import pytest
from aiohttp import FormData

from server.auth import get_session_device_folder
from server.handler import FILES_DIR


@pytest.mark.asyncio
async def test_upload_file(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    content = b'Hello, this is a test file!'
    data = FormData()
    data.add_field('relativePath', 'test_upload.txt')
    data.add_field('file', content, filename='test_upload.txt', content_type='text/plain')
    resp = await aiohttp_client.post('/upload', data=data, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    result = await resp.json()
    assert result['status'] == 'ok'
    assert result['file']['name'] == 'test_upload.txt'


@pytest.mark.asyncio
async def test_chunked_upload(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    content = b'A' * 100000  # ~100KB, split into chunks
    chunk_size = 30000
    total = len(content)

    resp = await aiohttp_client.post('/upload/init', json={
        'relativePath': 'chunked.txt',
        'name': 'chunked.txt',
        'size': total,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    init = await resp.json()
    assert init['status'] == 'ok'
    session_id = init['sessionId']

    for index in range(0, total, chunk_size):
        chunk = content[index:index + chunk_size]
        resp = await aiohttp_client.post(
            f'/upload/chunk?sessionId={session_id}&chunkIndex={index // chunk_size}&chunkSize={len(chunk)}',
            data=chunk,
            headers={'X-CSRF-Token': csrf_token, 'Content-Type': 'application/octet-stream'},
        )
        assert resp.status == 200, resp.text
        data = await resp.json()
        assert data['status'] == 'ok'
        assert data['received'] == index + len(chunk)

    resp = await aiohttp_client.post('/upload/status', json={
        'sessionId': session_id,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    status = await resp.json()
    assert status['received'] == total
    assert status['percent'] == 100

    resp = await aiohttp_client.post('/upload/complete', json={
        'sessionId': session_id,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    result = await resp.json()
    assert result['status'] == 'ok'
    assert result['file']['name'] == 'chunked.txt'
    assert result['size'] == total


@pytest.mark.asyncio
async def test_chunked_upload_cancel(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/upload/init', json={
        'relativePath': 'cancel.txt',
        'name': 'cancel.txt',
        'size': 1000,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    init = await resp.json()
    session_id = init['sessionId']

    resp = await aiohttp_client.post(
        f'/upload/chunk?sessionId={session_id}&chunkIndex=0&chunkSize=500',
        data=b'B' * 500,
        headers={'X-CSRF-Token': csrf_token, 'Content-Type': 'application/octet-stream'},
    )
    assert resp.status == 200

    resp = await aiohttp_client.post('/upload/cancel', json={
        'sessionId': session_id,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200

    # Completing a cancelled session should fail (session gone).
    resp = await aiohttp_client.post('/upload/complete', json={
        'sessionId': session_id,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 404


@pytest.mark.asyncio
async def test_list_files(aiohttp_client, auth_cookie):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.get('/files')
    assert resp.status == 200
    data = await resp.json()
    assert isinstance(data, dict)
    for category in ('images', 'videos', 'music', 'archives', 'documents', 'code', 'others'):
        assert category in data


@pytest.mark.asyncio
async def test_path_traversal_rejection(aiohttp_client, auth_cookie):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.get('/download/../../../etc/passwd')
    assert resp.status in (403, 404)


@pytest.mark.asyncio
async def test_create_folder(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/create-folder', json={'name': 'test_folder'}, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['status'] == 'ok'


@pytest.mark.asyncio
async def test_create_folder_invalid_name(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/create-folder', json={'name': '../evil'}, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 400


@pytest.mark.asyncio
async def test_delete_file(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    device_folder = get_session_device_folder(auth_cookie)
    device_dir = FILES_DIR / device_folder
    device_dir.mkdir(parents=True, exist_ok=True)
    test_file = device_dir / 'delete_me.txt'
    test_file.write_text('delete me')

    resp = await aiohttp_client.post('/delete-file', json={'path': 'delete_me.txt'}, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    assert not test_file.exists()


@pytest.mark.asyncio
async def test_rename_file(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    device_folder = get_session_device_folder(auth_cookie)
    device_dir = FILES_DIR / device_folder
    device_dir.mkdir(parents=True, exist_ok=True)
    old_file = device_dir / 'old_name.txt'
    old_file.write_text('rename me')

    resp = await aiohttp_client.post('/rename-file', json={
        'oldPath': 'old_name.txt', 'newName': 'new_name.txt',
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['status'] == 'ok'


@pytest.mark.asyncio
async def test_check_duplicate(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    device_folder = get_session_device_folder(auth_cookie)
    device_dir = FILES_DIR / device_folder
    device_dir.mkdir(parents=True, exist_ok=True)
    content = b'existing file'
    (device_dir / 'existing.txt').write_bytes(content)

    resp = await aiohttp_client.post('/check-duplicate', json={
        'name': 'existing.txt', 'size': len(content),
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['duplicate'] is True


@pytest.mark.asyncio
async def test_check_duplicate_no_match(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.post('/check-duplicate', json={
        'name': 'nonexistent_xyz.txt', 'size': 99999,
    }, headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['duplicate'] is False


@pytest.mark.asyncio
async def test_storage_info(aiohttp_client, auth_cookie):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    resp = await aiohttp_client.get('/api/storage')
    assert resp.status == 200
    data = await resp.json()
    assert 'totalSize' in data
    assert 'fileCount' in data
    assert 'diskTotal' in data
    assert 'diskFree' in data


@pytest.mark.asyncio
async def test_clear_history(aiohttp_client, auth_cookie, csrf_token):
    aiohttp_client.session.cookie_jar.update_cookies({'session': auth_cookie})
    device_folder = get_session_device_folder(auth_cookie)
    device_dir = FILES_DIR / device_folder
    device_dir.mkdir(parents=True, exist_ok=True)
    test_file = device_dir / 'to_clear.txt'
    test_file.write_text('clear me')

    resp = await aiohttp_client.post('/clear-history', headers={'X-CSRF-Token': csrf_token})
    assert resp.status == 200
    assert not test_file.exists()
