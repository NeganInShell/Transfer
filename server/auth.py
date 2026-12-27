import json
import secrets
import time

import bcrypt

from .config import AUTH_FILE, SESSION_TTL

SESSION_LONG_TTL = 30 * 24 * 3600  # 30 days for authenticated sessions

sessions: dict[str, dict] = {}
_last_session_cleanup = 0.0
SESSION_CLEANUP_INTERVAL = 300

_login_attempts: dict[str, list[float]] = {}
LOGIN_LOCKOUT_THRESHOLD_1 = 5
LOGIN_LOCKOUT_THRESHOLD_2 = 10
LOGIN_LOCKOUT_DURATION_1 = 30
LOGIN_LOCKOUT_DURATION_2 = 300


def _cleanup_expired_sessions():
    global _last_session_cleanup
    now = time.time()
    if now - _last_session_cleanup < SESSION_CLEANUP_INTERVAL:
        return
    _last_session_cleanup = now
    expired = [token for token, data in sessions.items()
               if now - data["created"] > (SESSION_LONG_TTL if data.get("long_lived") else SESSION_TTL)]
    for token in expired:
        sessions.pop(token, None)


def create_session(device_id: str | None = None, long_lived: bool = False):
    _cleanup_expired_sessions()
    token = secrets.token_urlsafe(32)
    sessions[token] = {
        "created": time.time(),
        "device_id": device_id or secrets.token_urlsafe(16),
        "last_active": time.time(),
        "long_lived": long_lived,
    }
    return token


def get_session(token: str):
    session = sessions.get(token)
    if not session:
        return None
    ttl = SESSION_LONG_TTL if session.get("long_lived") else SESSION_TTL
    if time.time() - session["created"] > ttl:
        sessions.pop(token, None)
        return None
    session["last_active"] = time.time()
    return session


def is_authorized(token: str) -> bool:
    session = get_session(token)
    return session is not None


def get_device_id(token: str) -> str | None:
    session = get_session(token)
    if session:
        return session.get("device_id")
    return None


def remove_session(token: str):
    sessions.pop(token, None)


# All authenticated devices share a single file space so that a file uploaded
# from one device (e.g. a phone) is visible and downloadable on another
# (e.g. a computer). This is the core "transfer between devices" behaviour.
SHARED_FILE_FOLDER = "shared"


def get_session_device_folder(token: str) -> str:
    return SHARED_FILE_FOLDER


def load_password_hash() -> str | None:
    if not AUTH_FILE.exists():
        return None
    try:
        data = json.loads(AUTH_FILE.read_text(encoding='utf-8'))
        return data.get('password_hash')
    except (json.JSONDecodeError, OSError):
        return None


def invalidate_all_sessions() -> None:
    sessions.clear()


def save_password_hash(password: str) -> None:
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=12))
    tmp = AUTH_FILE.with_name(AUTH_FILE.name + '.tmp')
    tmp.write_text(
        json.dumps({'password_hash': password_hash.decode('utf-8')}),
        encoding='utf-8',
    )
    import os
    os.replace(tmp, AUTH_FILE)
    invalidate_all_sessions()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception:
        return False


def is_password_set() -> bool:
    return load_password_hash() is not None


def clear_password_hash() -> bool:
    """Host-only recovery: remove the stored password so the next boot
    shows the set-password screen again. Only callable from local code
    (CLI on the host), never from a remote request."""
    if not AUTH_FILE.exists():
        return False
    AUTH_FILE.unlink()
    invalidate_all_sessions()
    return True


def check_login_lockout(ip: str) -> bool:
    now = time.time()
    attempts = _login_attempts.get(ip, [])
    attempts = [t for t in attempts if now - t < LOGIN_LOCKOUT_DURATION_2]
    _login_attempts[ip] = attempts

    if len(attempts) >= LOGIN_LOCKOUT_THRESHOLD_2:
        return True
    return len(attempts) >= LOGIN_LOCKOUT_THRESHOLD_1 and now - attempts[-LOGIN_LOCKOUT_THRESHOLD_1] < LOGIN_LOCKOUT_DURATION_1


def record_login_failure(ip: str) -> None:
    _login_attempts.setdefault(ip, []).append(time.time())


def clear_login_failures(ip: str) -> None:
    _login_attempts.pop(ip, None)
