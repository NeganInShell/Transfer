# هاندر health: وضعیت عمومی سرور (بدون نیاز به احراز هویت).
from aiohttp import web

from .config import APP_AUTHOR
from .routes_helpers import _current_server_name


async def health_handler(request: web.Request):
    return web.json_response({'status': 'ok', 'app': await _current_server_name(), 'author': APP_AUTHOR})
