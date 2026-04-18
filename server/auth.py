import hashlib
import secrets
import time
from typing import Dict, Optional

SESSION_TTL = 3600  # 1 hour

# Main session table.
# Token is now the only key, and 'authorized' field is removed.
sessions: Dict[str, dict] = {}


# -----------------------------------
# SESSION CREATION
# -----------------------------------

def create_session():
    """
    Creates a new session with a random token.
    """
    token = secrets.token_urlsafe(32)

    sessions[token] = {
        "created": time.time(),
    }

    return token


# -----------------------------------
# SESSION RETRIEVAL
# -----------------------------------

def get_session(token: str):
    session = sessions.get(token)
    if not session:
        return None

    # TTL check
    if time.time() - session["created"] > SESSION_TTL:
        sessions.pop(token, None)
        return None

    return session


# -----------------------------------
# AUTH CHECK (simplified)
# -----------------------------------

def is_authorized(token: str) -> bool:
    """
    Checks if a session token exists and is still valid (within TTL).
    """
    session = get_session(token)
    return session is not None
