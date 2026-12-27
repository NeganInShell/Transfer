# هاندرهای کمکی: محافظت، کوکی سشن و خواندن تنظیمات فعلی.
from contextlib import suppress
from functools import wraps

from aiohttp import web

from .auth import is_authorized
from .config import APP_NAME, PORT
from .state import SETTINGS


def _safe_print(*args, **kwargs):
    with suppress(Exception):
        print(*args, **kwargs)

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
