# Negan Transfer

Created by `NeganInShell`

## فارسی

نگن ترنسفر یک ابزار انتقال فایل داخل شبکه محلی است که بین گوشی، لپ‌تاپ و کامپیوتر کار می‌کند.

### شیوه کار پروژه
1. سرور را با اجرای `python run.py` یا `./start.sh` بالا می‌آوری.
2. روی دستگاهی که فایل‌ها باید روی آن دریافت شوند، آدرس LAN برنامه باز می‌شود.
3. هر دستگاهی که وارد برنامه می‌شود، اول در صفحه ورود اسم خودش را وارد می‌کند.
4. بعد از ورود، کاربر وارد داشبورد اصلی می‌شود.
5. در داشبورد:
   - در بخش `انتقال` فایل یا پوشه آپلود می‌شود.
   - در بخش `فایل‌ها` فایل‌های دریافت‌شده نمایش داده می‌شوند.
   - در بخش `دستگاه‌ها` دستگاه‌های متصل و دستگاه‌های شبکه دیده می‌شوند.
   - در بخش `تنظیمات` نام سرور، زبان، بازه بروزرسانی و پورت تنظیم می‌شود.
6. در دسکتاپ، جابه‌جایی بین بخش‌ها از طریق نوار بالا انجام می‌شود.
7. در موبایل، همین بخش‌ها داخل سایدبار ریسپانسیو قرار دارند.
8. فایل‌های آپلودشده داخل پوشه `shared/` ذخیره می‌شوند.
9. برای دانلود چند فایل با هم، امکان ساخت ZIP موقت وجود دارد.

### اجرای پروژه
```bash
./install.sh
./start.sh
```
یا:
```bash
python run.py
```

### نکته مهم
- همه دستگاه‌ها باید روی یک شبکه محلی یا Wi-Fi مشترک باشند.
- اگر پورت را در تنظیمات تغییر بدهی، باید برنامه را یک‌بار ری‌استارت کنی.

---

## English

Negan Transfer is a local network file transfer tool that works between phones, laptops, and desktop computers.

### How The Project Works
1. You start the server with `python run.py` or `./start.sh`.
2. The LAN address is opened on the device that should receive files.
3. Every device entering the app first types its device name on the welcome screen.
4. After that, the user enters the main dashboard.
5. Inside the dashboard:
   - The `Transfer` section is used to upload files or folders.
   - The `Files` section shows received files.
   - The `Devices` section shows connected devices and LAN-discovered devices.
   - The `Settings` section is used for server name, language, refresh interval, and port.
6. On desktop, navigation is shown in the top navbar.
7. On mobile, the same sections are shown inside a responsive sidebar.
8. Uploaded files are stored in the `shared/` directory.
9. Temporary ZIP bundles can be generated for downloading multiple files together.

### Run
```bash
./install.sh
./start.sh
```
Or:
```bash
python run.py
```

### Important Notes
- All devices must be connected to the same local network or Wi-Fi.
- If you change the port in Settings, restart the app once to apply it.
# negan-transfer
# Transfer
# Transfer
# Transfer
