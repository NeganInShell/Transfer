"""Tests for health, info, and basic server endpoints."""
import pytest


@pytest.mark.asyncio
async def test_health(aiohttp_client):
    resp = await aiohttp_client.get('/health')
    assert resp.status == 200
    data = await resp.json()
    assert data['status'] == 'ok'
    assert 'app' in data
    assert 'author' in data


@pytest.mark.asyncio
async def test_info(aiohttp_client):
    resp = await aiohttp_client.get('/api/info')
    assert resp.status == 200
    data = await resp.json()
    assert 'appName' in data
    assert 'settings' in data
    assert 'port' in data


@pytest.mark.asyncio
async def test_qr(aiohttp_client):
    resp = await aiohttp_client.get('/api/qr')
    assert resp.status == 200
    content = await resp.text()
    assert 'svg' in content.lower()


@pytest.mark.asyncio
async def test_peers(aiohttp_client):
    resp = await aiohttp_client.get('/api/peers')
    assert resp.status == 200
    data = await resp.json()
    assert 'peers' in data


@pytest.mark.asyncio
async def test_csrf_token(aiohttp_client, authenticated_client):
    resp = await authenticated_client.get('/api/csrf')
    assert resp.status == 200
    data = await resp.json()
    assert 'csrfToken' in data
    assert len(data['csrfToken']) > 10


@pytest.mark.asyncio
async def test_settings_get(aiohttp_client, authenticated_client):
    resp = await authenticated_client.get('/api/settings')
    assert resp.status == 200
    data = await resp.json()
    assert 'settings' in data


@pytest.mark.asyncio
async def test_settings_update(aiohttp_client, authenticated_client):
    resp = await authenticated_client.post('/api/settings', json={
        'serverName': 'Test Server',
    }, headers={'X-CSRF-Token': authenticated_client.csrf_token})
    assert resp.status == 200
    data = await resp.json()
    assert data['settings']['serverName'] == 'Test Server'


@pytest.mark.asyncio
async def test_hardware(aiohttp_client, authenticated_client):
    resp = await authenticated_client.get('/api/hardware')
    assert resp.status == 200
    data = await resp.json()
    assert 'system' in data
    assert 'cpu' in data
    assert 'memory' in data
