import secrets
import time
from collections import defaultdict

from aiohttp import web

CSRF_TOKEN_EXPIRY = 3600
# token -> (session_token, created_at). A CSRF token is only valid for the
# session it was issued for, so a token obtained with one session cannot be
# replayed against another session.
csrf_tokens: dict[str, tuple[str, float]] = {}
_last_cleanup = 0.0

RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX = 100
rate_limit_store: dict[str, list] = defaultdict(list)

# The chunked upload endpoints stream large files as many small chunk
# requests (one per 8MB). Counting those toward the per-IP request budget
# makes heavy transfers impossible: a ~1 GB file needs 128+ chunk requests
# in a single minute, so the limiter returns 429 partway through the upload.
# These endpoints are already protected by session auth, CSRF tokens, a chunk
# size cap (see handler.py) and the per-request body size limit, so they are
# exempt from the request-count limiter.
RATE_LIMIT_EXEMPT_PREFIXES = ('/upload',)



def generate_csrf_token(session_token: str) -> str:
    _maybe_cleanup()
    token = secrets.token_urlsafe(32)
    csrf_tokens[token] = (session_token, time.time())
    return token


def validate_csrf_token(token: str | None, session_token: str | None = None) -> bool:
    if not token or not session_token or token not in csrf_tokens:
        return False
    stored_session, created = csrf_tokens[token]
    if stored_session != session_token:
        return False
    if time.time() - created > CSRF_TOKEN_EXPIRY:
        csrf_tokens.pop(token, None)
        return False
    # Reusable within its session (the frontend fetches one token per boot
    # and reuses it); binding to the session prevents cross-session replay.
    return True


def invalidate_csrf_tokens_for_session(session_token: str) -> None:
    for token, (stored, _created) in list(csrf_tokens.items()):
        if stored == session_token:
            csrf_tokens.pop(token, None)


def _maybe_cleanup():
    global _last_cleanup
    now = time.time()
    if now - _last_cleanup < 300:
        return
    _last_cleanup = now
    expired = [t for t, (_session, created) in csrf_tokens.items() if now - created > CSRF_TOKEN_EXPIRY]
    for t in expired:
        csrf_tokens.pop(t, None)
    expired_ips = [ip for ip, times in rate_limit_store.items() if not times or all(now - t > RATE_LIMIT_WINDOW for t in times)]
    for ip in expired_ips:
        rate_limit_store.pop(ip, None)
    try:
        from .auth import _cleanup_expired_sessions
        _cleanup_expired_sessions()
    except Exception:
        pass


def check_rate_limit(client_ip: str) -> bool:
    _maybe_cleanup()
    now = time.time()
    rate_limit_store[client_ip] = [
        t for t in rate_limit_store[client_ip] if now - t < RATE_LIMIT_WINDOW
    ]
    if len(rate_limit_store[client_ip]) >= RATE_LIMIT_MAX:
        return False
    rate_limit_store[client_ip].append(now)
    return True


def create_rate_limit_middleware():
    @web.middleware
    async def middleware(request: web.Request, handler):
        # Prefer the session identity over the shared IP so one user behind
        # a NAT cannot exhaust everyone else's budget. /upload stays
        # exempt (large files need many chunk requests) but stays auth+CSRF
        # protected.
        key = request.cookies.get('session') or (request.remote or 'unknown')
        if not request.path.startswith(RATE_LIMIT_EXEMPT_PREFIXES) and not check_rate_limit(key):
            return web.Response(status=429, text='Too many requests')
        return await handler(request)
    return middleware


def create_csrf_middleware():
    exempt_paths = {'/api/auth/set-password', '/api/auth/login', '/disconnect'}

    @web.middleware
    async def middleware(request: web.Request, handler):
        if request.method in ('POST', 'PUT', 'DELETE', 'PATCH') and request.path not in exempt_paths:
            csrf_token = request.headers.get('X-CSRF-Token')
            if not validate_csrf_token(csrf_token, request.cookies.get('session')):
                return web.Response(status=403, text='CSRF validation failed')
        return await handler(request)
    return middleware
