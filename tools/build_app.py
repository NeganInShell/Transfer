# اعتبارسنجی قطعات فرانت‌اند (web/parts): هر قطعه مستقل و با defer به ترتیب بارگذاری می‌شود.
# فایل تجمیعی web/app.js ساخته نمی‌شود؛ index.html مستقیماً قطعات را بارگذاری می‌کند.
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORDER = [
    "auth.js",
    "i18n_nav.js",
    "files_render.js",
    "files_actions.js",
    "devices_storage.js",
    "remote_rtc.js",
    "chat_admin.js",
    "upload.js",
    "theme_background.js",
    "websocket_handlers.js",
    "dashboard_init.js",
]


def main() -> int:
    for name in ORDER:
        path = ROOT / "web" / "parts" / name
        if not path.is_file():
            print(f"missing: {path}")
            return 1
        result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        if result.returncode != 0:
            print(f"syntax error in {path}: {result.stderr}")
            return 1
        print(f"ok: {path} ({len(path.read_text().splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
