# محدودیت سرعت آپلود/دانلود (MB/s؛ 0 = نامحدود).
# وقتی حد تعیین شده باشد، ارسال/پاسخ با خوابِ متناسب با حجمِ پردازش‌شده
# کند می‌شود؛ وقتی 0 است هیچ تأخیر اضافه نمی‌شود.
import time

from ..state import SETTINGS


def current_limit(kind: str) -> int:
    try:
        value = SETTINGS._settings.get(kind, 0)
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0
    except Exception:
        return 0


async def throttle_to_rate(done_bytes: int, started_at: float, limit_mb_s: int):
    if limit_mb_s <= 0 or started_at <= 0:
        return
    target_seconds = done_bytes / (limit_mb_s * 1_000_000)
    elapsed = time.time() - started_at
    if target_seconds > elapsed:
        import asyncio
        await asyncio.sleep(target_seconds - elapsed)
