from pathlib import Path


def safe_join_path(base: Path, user_path: str) -> Path | None:
    """
    Safely join a user-provided path to a base directory.
    Prevents path traversal attacks.

    Returns:
        Path if safe
        None if invalid
    """
    try:
        base = base.resolve()
        target = (base / user_path).resolve()

        if not str(target).startswith(str(base)):
            return None

        return target

    except Exception:
        return None
