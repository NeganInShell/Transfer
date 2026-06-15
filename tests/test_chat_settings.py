"""Tests for chat, settings, and utility functions."""
import pytest

from server.services.chat import clear_messages, get_messages, get_unread_count, mark_read, send_message


def test_send_message():
    clear_messages()
    msg = send_message('User1', 'Device1', 'Hello world')
    assert msg['sender'] == 'User1'
    assert msg['text'] == 'Hello world'
    assert msg['id'] is not None


def test_get_messages():
    clear_messages()
    send_message('User1', 'Device1', 'msg1')
    send_message('User2', 'Device2', 'msg2')
    msgs = get_messages()
    assert len(msgs) == 2


def test_get_messages_since():
    clear_messages()
    send_message('User1', 'Device1', 'old')
    import time
    time.sleep(0.01)
    cutoff = time.time()
    time.sleep(0.01)
    send_message('User1', 'Device1', 'new')
    msgs = get_messages(since=cutoff)
    assert len(msgs) == 1
    assert msgs[0]['text'] == 'new'


def test_unread_count():
    clear_messages()
    msg1 = send_message('User1', 'Device1', 'msg1')
    msg2 = send_message('User1', 'Device1', 'msg2')
    assert get_unread_count() == 2
    mark_read([msg1['id']])
    assert get_unread_count() == 1


def test_clear_messages():
    clear_messages()
    send_message('User1', 'Device1', 'msg')
    assert len(get_messages()) > 0
    clear_messages()
    assert len(get_messages()) == 0


def test_message_limit():
    clear_messages()
    for i in range(600):
        send_message('User', 'Device', f'msg{i}')
    msgs = get_messages(limit=1000)
    assert len(msgs) == 500


import tempfile
from pathlib import Path

from server.services.settings_store import SettingsStore


@pytest.mark.asyncio
async def test_settings_load_save():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / 'test_settings.json'
        store = SettingsStore(path=path)
        settings = await store.get()
        assert 'serverName' in settings
        settings = await store.update({'serverName': 'Test'})
        assert settings['serverName'] == 'Test'
        loaded = SettingsStore(path=path)
        assert (await loaded.get())['serverName'] == 'Test'
