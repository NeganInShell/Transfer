# Transfer

Fast local network file transfer between phones, laptops, and desktop computers.

Created by **NeganInShell**

> **هشدار / Warning:** This application is designed for local network use only. Do not expose it to the public internet.
> این برنامه فقط برای شبکه محلی (LAN) طراحی شده است. آن را در اینترنت عمومی در دسترس قرار ندهید.

---

## فهرست (Persian)

- [ویژگی‌ها](#ویژگی‌ها)
- [پیش‌نیازها](#پیش‌نیازها)
- [نصب روی توزیع‌های لینوکس](#نصب-روی-توزیع‌های-لینوکس)
  - [Ubuntu / Debian](#ubuntu--debian)
  - [Fedora / RHEL / CentOS](#fedora--rhel--centos)
  - [Arch Linux / Manjaro](#arch-linux--manjaro)
  - [openSUSE](#opensuse)
- [نصب روی ویندوز](#نصب-روی-ویندوز)
- [نسخهٔ نصب آمادهٔ ویندوز](#نسخه-نصب-آماده-ویندوز-بدون-نیاز-به-پایتون)
- [اجرای برنامه](#اجرای-برنامه)
- [آپلود تکه‌ای با رفع‌شده (Chunked Upload + Resume)](#آپلود-تکه-ای-با-رفع-شده-chunked-upload--resume)
- [دسترسی از گوشی (مشکل باز نشدن روی موبایل)](#دسترسی-از-گوشی-مشکل-باز-نشدن-روی-موبایل)
- [HTTPS و گواهی‌نامه](#https-و-گواهی‌نامه)
- [ابزار خط فرمان (CLI)](#ابزار-خط-فرمان-cli)
- [رفع اشکال](#رفع-اشکال)
- [امنیت](#امنیت)
- [مجوز](#مجوز)

---

## ویژگی‌ها

- آپلود/دانلود فایل‌ها و پوشه‌ها
- آپلود تکه‌ای با رفع‌شده (Chunked upload با Resume) و محدودسازی هم‌زمانی
- پشتیبانی از کشیدن و رها کردن (Drag & Drop)
- دانلود چندفایله به صورت ZIP
- به‌روزرسانی لحظه‌ای با WebSocket
- کشف خودکار دستگاه‌ها در شبکه محلی (LAN)
- کد QR برای اتصال سریع
- پشتیبانی از HTTPS با گواهی‌نامه خودامضا (self-signed)
- محافظت CSRF و محدودیت نرخ درخواست (Rate Limiting)
- مدیریت فایل: حذف، تغییر نام، ساخت پوشه
- لینک اشتراک‌گذاری با زمان انقضا
- جستجو، مرتب‌سازی و فیلتر فایل‌ها
- تشخیص فایل تکراری
- ۵ تم + تم خودکار سیستم + پس‌زمینه دلخواه
- ترجمه (انگلیسی / فارسی)
- نمایش اطلاعات سخت‌افزار
- ابزار همراه خط فرمان (CLI)
- حالت همگام‌سازی پوشه (آزمایشی)
- چت بین دستگاه‌ها
- تست سرعت شبکه
- مشاهده دوربین/صفحه‌نمایش از راه دور
- پیش‌نمایش اسناد (PDF، متن، کد)
- میانبرهای صفحه‌کلید
- محدودیت سرعت آپلود/دانلود
- پشتیبانی PWA (نصب به عنوان اپلیکیشن)

---

## پیش‌نیازها

- پایتون (Python) نسخه ۳.۱۰ یا بالاتر
- `pip` (نصب‌کننده بسته‌های پایتون)
- دسترسی به شبکه محلی یکسان بین دستگاه‌ها
- (اختیاری برای HTTPS معتبر) ابزار `mkcert` یا `openssl`

---

## نصب روی توزیع‌های لینوکس

ابتدا پیش‌نیازهای عمومی را نصب کنید، سپس طبق توزیع خود پیش بروید.

### Ubuntu / Debian

```bash
# نصب پایتون و ابزارهای مورد نیاز
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

# اجرای نصب‌کننده
./install.sh
```

اگر `python3-venv` نصب نباشد، خطای «ensurepip is not available» دریافت می‌کنید؛ با دستور بالا نصب می‌شود.

### Fedora / RHEL / CentOS

```bash
# نصب پایتون
sudo dnf install -y python3 python3-pip git

# اجرای نصب‌کننده
./install.sh
```

در RHEL/CentOS ممکن است لازم باشد مخزن «EPEL» فعال شود:
```bash
sudo dnf install -y epel-release
```

### Arch Linux / Manjaro

```bash
# نصب پایتون
sudo pacman -S --needed python git

# اجرای نصب‌کننده
./install.sh
```

### openSUSE

```bash
# نصب پایتون
sudo zypper install -y python3 python3-pip git

# اجرای نصب‌کننده
./install.sh
```

> **نکته برای همه توزیع‌ها:** اسکریپت `install.sh` یک محیط مجازی (virtualenv) در پوشه `.venv` می‌سازد و بسته‌ها را نصب می‌کند. نیازی به نصب سراسری بسته‌ها نیست.

---

## نصب روی ویندوز

۱. **نصب Python:** از [python.org](https://www.python.org/downloads/windows/) آخرین نسخه Python 3.10+ را دانلود و نصب کنید.
   حتماً گزینه‌ی **«Add python.exe to PATH»** را در اول صفحه نصب تیک بزنید.

۲. **نصب Git for Windows (اختیاری):** از [git-scm.com](https://git-scm.com/) نصب کنید (برای دریافت پروژه).

۳. **باز کردن Terminal:**
   - دکمه‌ی `Win` را بزنید، عبارت `PowerShell` را تایپ کنید و Enter بزنید.
   - یا با راست‌کلیک روی پوشه پروژه، گزینه‌ی «Open in Terminal» را انتخاب کنید.

۴. **نصب:**

   در PowerShell داخل پوشه پروژه:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python generate_icons.py
   ```

   اگر با خطای اجرای اسکریپت (Execution Policy) مواجه شدید:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

۵. **اجرا:**

   ```powershell
   python generate_ssl.py
   python run.py
   ```

   یا به سادگی:

   ```powershell
   python run.py
   ```

   (در اولین اجرا، گواهی‌نامه‌های SSL در صورت نبودن ساخته می‌شوند.)

> در ویندوز، آدرس LAN معمولاً به درستی شناسایی می‌شود. اگر آنتی‌ویروس یا Windows Defender فایروال دارد،
> اجازه دسترسی به پورت ۸۰۰۰ را برای شبکه خصوصی (Private) بدهید.

---

## نسخهٔ نصب آمادهٔ ویندوز (بدون نیاز به پایتون)

فایل نصب آمادهٔ ویندوز (Python و همهٔ وابستگی‌ها همراه آن است) در پوشهٔ `releases/windows/` قرار دارد.

### نصب

1. فایل `NeganTransfer_Setup.exe` را از پوشهٔ `releases/windows/` دانلود کنید.
2. روی آن دوبار کلیک کنید و نصب را کامل کنید؛ نصب‌کننده به‌صورت خودکار قانون فایروال (پورت ۸۰۰۰، شبکهٔ خصوصی) را اضافه می‌کند.
3. برنامه را از منوی استارت (Negan Transfer) اجرا کنید و آدرس نمایش‌داده‌شده را روی گوشی/لپ‌تاپ داخل همان شبکه باز کنید.

### اگر نصب/اجرا توسط امنیت ویندوز بلاک شد

ویندوز ۱۱ از نسخه‌های ۲۴H2 به بعد ممکن است برنامه‌های بدون امضای دیجیتال را مسدود کند و پیام‌هایی مثل
`blocked by your organization's Device Guard policy` یا `unable to execute file in the temporary directory. Setup aborted` نشان دهد.

این اتفاق به این دلیل است که سیاست احتمالی «Verified/Reputable Apps» (App control) در ویندوز رای تنها فایل‌های امضاشده با اعتبار اجرا می‌کند و خروجی فعلی هنوز امضا ندارد. راه‌حل‌ها (به ترتیب):

1. **اجازهٔ دستی:** در `Windows Security` → **Protection history** (تاریخچهٔ محافظت) یا صفحهٔ **App control**، بلاک مربوط به `run.exe` را پیدا کنید و دکمهٔ **Allow** را بزنید.
2. **خاموش کردن App control:** اگر صفحهٔ App control در Windows Security اجازه می‌دهد، آن را خاموش کنید (این گزینه فقط در حالت‌های Evaluation/Evaluate معمول است؛ در حالت Enforce اجازهٔ خاموش شدن نیست).
3. **مسیر سازمانی:** اگر این سیاست توسط سازمان (MDM/Intune) یا نرم‌افزار مدیریتی اعمال شده، از پشتیبانی سازمان بخواهید تا برنامهٔ امضاشده یا استثنا (Exclusion) را فعال کند.
4. **امضای دیجیتال (راه‌حل قطعی):** فایل اجرایی را با گواهی امضای کد معتبر (مثلاً Azure Trusted Signing یا گواهی تجاری OV/EV) امضا کنید تا روی همهٔ سیستم‌ها بدون بلاک اجرا شود:

   ```powershell
   signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td sha256 /a dist\run\run.exe
   iscc setup.iss
   ```

> روی سیستم‌هایی که چنین سیاستی ندارند (اکثر نسخه‌های خانگی با App control خاموش)، فایل بدون هیچ اقدام اضافه‌ای نصب و اجرا می‌شود.
> برای اجرای سریع روی سیستم توسعه، می‌توانید بدون نصب از `python run.py` استفاده کنید.

### ساخت دوبارهٔ نصب‌کننده (توسعه‌دهندگان)

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm run.spec
iscc setup.iss
```

خروجی در `Output\NeganTransfer_Setup.exe` ساخته می‌شود؛ کافی است آن را در `releases/windows/` قرار دهید.

---

## اجرای برنامه

روی لینوکس:

```bash
./start.sh
# یا:
python run.py
```

روی ویندوز:

```powershell
python run.py
```

سرور روی `http://0.0.0.0:8000` (و در صورت وجود گواهی، `https://0.0.0.0:8443`) اجرا می‌شود.
آدرس LAN که در ترمینال نمایش داده می‌شود را روی هر دستگاهی در همان شبکه باز کنید.

> **نکته:** هنگام اجرا، برنامه ابتدا بررسی می‌کند که پورت ۸۰۰۰ (و ۸۴۴۳) آزاد باشد؛
> اگر نمونهٔ قبلی سرور هنوز در حال اجرا باشد، آن را به‌صورت خودکار می‌بندد (`address already in use` رخ نمی‌دهد).
> برای خاموشی، کافیست `Ctrl+C` بزنید؛ سرور بدون لاگ کثیف و با پیام «Goodbye» خاموش می‌شود.

---

## آپلود تکه‌ای با رفع‌شده (Chunked Upload + Resume)

آپلود فایل‌ها به‌جای یک درخواست multipart، به تکه‌های ۸MB تقسیم و به‌تدریج ارسال می‌شود. این روش:

- **پیشرفت دقیق:** درصد پیشرفت هر تکه و کل آپلود در زمان واقعی نمایش می‌شود.
- **رفع‌شده (Resume):** اگر اتصال قطع شود یا مرورگر ببندید، آپلود از تکهٔ آخرین ارسال‌شده ادامه می‌شود و از صفر شروع نمی‌شود.
- **لغو شدن:** می‌توانید هر آپلود را در حال اجرا لغو کنید.
- **محدودسازی هم‌زمانی:** حداکثر ۳ آپلود هم‌زمان انجام می‌شود تا بار شبکه پاشد.

---

## دسترسی از گوشی (مشکل باز نشدن روی موبایل)

اگر صفحه روی گوشی باز نمی‌شود یا سیاه نمایش داده می‌شود، موارد زیر را بررسی کنید:

1. **یکی بودن شبکه (Wi-Fi):** گوشی و کامپیوتر باید روی یک شبکه Wi-Fi / LAN باشند.
   شبکه‌های مهمان (Guest) یا داده‌ی موبایل (LTE/4G/5G) معمولاً اجازه ارتباط دستگاه‌ها را نمی‌دهند.

2. **آدرس صحیح:** از همان آدرسی استفاده کنید که در ترمینال چاپ شده است
   (مثلاً `http://192.168.1.10:8000`). برنامه بهترین آدرس LAN را تشخیص می‌دهد،
   اما اگر درون ماشین مجازی (VM)، داکر (Docker) یا پشت VPN هستید، ممکن است آدرس اشتباهی نمایش دهد.
   در آن صورت آدرس LAN واقعی کامپیوتر میزبان را وارد کنید.

3. **فایروال (دیوار آتش):** پورت ۸۰۰۰ (و ۸۴۴۳ برای HTTPS) باید باز باشد.

   - **UFw (اکثر اوبونتوها):**
     ```bash
     sudo ufw allow 8000/tcp
     sudo ufw allow 8443/tcp
     ```
   - **firewalld (Fedora/RHEL/CentOS):**
     ```bash
     sudo firewall-cmd --add-port=8000/tcp --permanent
     sudo firewall-cmd --add-port=8443/tcp --permanent
     sudo firewall-cmd --reload
     ```
   - **Arch / openSUSE:** با `iptables` یا رابط گرافیکی دیوار آتش پورت‌ها را باز کنید.
   - **ویندوز:** در Windows Defender Firewall اجازه دسترسی به پورت ۸۰۰۰ را بدهید.

4. **کش مرورگر:** اگر صفحه سیاه ماند، کش را پاک کنید یا در حالت ناشناس (Incognito) باز کنید.
   (لایه‌ی بارگذاری دیباگ اکنون به صورت خودکار حذف می‌شود تا صفحه هرگز سیاه نماند.)

5. **HTTPS روی موبایل:** برای دوربین/صفحه‌نمایش از راه دور، HTTPS لازم است.
   در اندروید، گواهی‌نامه ریشه (CA) را از بخش تنظیمات نصب کنید (به بخش HTTPS مراجعه کنید).

---

## HTTPS و گواهی‌نامه

گواهی‌نامه‌های خودامضا به صورت خودکار ساخته می‌شوند. برای اندروید:

1. در گوشی آدرس `http://<server-ip>:8000` را باز کنید.
2. به بخش تنظیمات (Settings) بروید و «Install HTTPS Certificate» را انتخاب کنید.
3. فایل ریشه CA را دانلود و نصب کنید.
4. حالا `https://<server-ip>:8443` بدون هشدار مرورگر باز می‌شود.

اگر `mkcert` نصب باشد، گواهی معتبرتری ساخته می‌شود:
```bash
# نصب mkcert (مثال اوبونتو)
sudo apt install -y mkcert libnss3-tools
mkcert -install
./start.sh
```

---

## ابزار خط فرمان (CLI)

```bash
# اتصال به سرور
./transfer-cli.py connect http://192.168.1.5:8000

# ارسال فایل‌ها
./transfer-cli.py send photo.jpg
./transfer-cli.py send ./my_folder/

# لیست فایل‌های موجود
./transfer-cli.py list

# دانلود یک فایل
./transfer-cli.py get photo.jpg

# بررسی وضعیت سرور
./transfer-cli.py status
```

---

## رفع اشکال

### صفحه روی موبایل سیاه است
کش مرورگر را پاک کنید یا در حالت ناشناس باز کنید. لایه بارگذاری دیباگ اکنون خودکار حذف می‌شود.

### فایل‌ها نمایش داده نمی‌شوند
مطمئن شوید همه دستگاه‌ها روی یک شبکه/Wi-Fi هستند.
همهٔ دستگاه‌های لاگین‌شده یک فضای اشتراکی واحد دارند: فایلی که از گوشی آپلود می‌کنید
روی کامپیوتر (و برعکس) هم دیده و دانلود می‌شود. اگر فایلی پس از آپلود ظاهر نشد،
صفحه را رفرش کنید (بروزرسانی لحظه‌ای با WebSocket انجام می‌شود).

### هشدار گواهی HTTPS
گواهی ریشه CA را از بخش Settings > SSL Setup نصب کنید.

### تغییر پورت اعمال نمی‌شود
پس از تغییر پورت در تنظیمات، سرور را مجدداً راه‌اندازی کنید.

### تست سرعت کار نمی‌کند
هم‌اکنون تست سرعت دانلود/آپلود اصلاح شده و به درستی کار می‌کند.

---

## امنیت

ویژگی‌های امنیتی کلیدی:

- محافظت در برابر Path Traversal
- جلوگیری از XSS (تمام محتوای کاربر escapes می‌شود)
- محافظت CSRF روی endpoint‌های تغییر‌دهنده وضعیت
- محدودیت نرخ درخواست (Rate Limiting) به تفکیک IP
- احراز هویت مبتنی بر نشست (Session)
- پشتیبانی HTTPS

---

## مجوز

این پروژه متن‌باز است. ساخته شده توسط NeganInShell.

---
---

# Transfer (English)

Fast local network file transfer between phones, laptops, and desktop computers.

Created by **NeganInShell**

> **Warning:** This application is designed for local network use only. Do not expose it to the public internet.

## Table of Contents (English)

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Install on Linux distributions](#install-on-linux-distributions)
  - [Ubuntu / Debian](#ubuntu--debian-1)
  - [Fedora / RHEL / CentOS](#fedora--rhel--centos-1)
  - [Arch Linux / Manjaro](#arch-linux--manjaro-1)
  - [openSUSE](#opensuse-1)
- [Install on Windows](#install-on-windows)
- [Prebuilt Windows installer](#prebuilt-windows-installer-no-python-needed)
- [Running the app](#running-the-app)
- [Chunked upload with resume](#chunked-upload-with-resume)
- [Access from phone (page not loading on mobile)](#access-from-phone-page-not-loading-on-mobile)
- [HTTPS and certificates](#https-and-certificates)
- [CLI usage](#cli-usage)
- [Troubleshooting](#troubleshooting)
- [Security](#security-1)
- [License](#license)

---

## Features

- Upload/download files and folders
- Chunked upload with resume and concurrency limits
- Drag & drop support
- Multi-file ZIP download
- WebSocket real-time updates
- Device discovery on LAN
- QR code for quick connection
- HTTPS with self-signed certificates
- CSRF protection and rate limiting
- File management: delete, rename, create folder
- Share links with expiration
- Search, sort, and filter files
- Duplicate file detection
- 5 themes + auto system theme + custom background
- Translations (English / Farsi)
- Hardware info display
- CLI companion tool
- Folder sync mode (experimental)
- Chat between devices
- Network speed test
- Remote camera/screen viewing
- Document preview (PDF, text, code)
- Keyboard shortcuts
- Speed limits for upload/download
- PWA support

---

## Prerequisites

- Python 3.10+
- `pip`
- Devices on the same local network
- (optional, for trusted HTTPS) `mkcert` or `openssl`

---

## Install on Linux distributions

Install the common prerequisites first, then follow your distribution.

### Ubuntu / Debian

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

# ./install.sh
```

If `python3-venv` is missing you will see "ensurepip is not available"; the command above installs it.

### Fedora / RHEL / CentOS

```bash
sudo dnf install -y python3 python3-pip git

# ./install.sh
```

On RHEL/CentOS you may need EPEL:
```bash
sudo dnf install -y epel-release
```

### Arch Linux / Manjaro

```bash
sudo pacman -S --needed python git

# ./install.sh
```

### openSUSE

```bash
sudo zypper install -y python3 python3-pip git

# ./install.sh
```

> **Note for all distros:** `install.sh` creates a virtualenv in `.venv` and installs dependencies there. No system-wide packages required.

---

## Install on Windows

1. **Install Python:** download and install the latest Python 3.10+ from [python.org](https://www.python.org/downloads/windows/).
   Make sure to tick **"Add python.exe to PATH"** on the first installer screen.

2. **Install Git for Windows (optional):** from [git-scm.com](https://git-scm.com/) (to clone the project).

3. **Open a Terminal:**
   - Press `Win`, type `PowerShell`, press Enter.
   - Or right-click the project folder and choose "Open in Terminal".

4. **Install:**

   Inside the project folder, in PowerShell:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   python generate_icons.py
   ```

   If you hit a script-execution error:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

5. **Run:**

   ```powershell
   python generate_ssl.py
   python run.py
   ```

   or simply:

   ```powershell
   python run.py
   ```

   (on first run, SSL certificates are generated automatically if missing.)

> On Windows the LAN address is usually detected correctly. If Windows Defender Firewall blocks it,
> allow access to port 8000 for the Private network.

---

## Prebuilt Windows installer (no Python needed)

A ready-to-run Windows installer (Python + all dependencies bundled) is available at `releases/windows/NeganTransfer_Setup.exe`.

### Install

1. Download `NeganTransfer_Setup.exe` from `releases/windows/`.
2. Double-click it and complete the wizard. The installer automatically adds a firewall rule (port 8000, Private profile).
3. Launch "Negan Transfer" from the Start menu and open the printed LAN address on your phone/laptop on the same network.

### If Windows Security blocks install/run

Windows 11 builds 24H2+ may block unsigned executables with messages like
`blocked by your organization's Device Guard policy` or
`unable to execute file in the temporary directory. Setup aborted`.

That happens when an "Verified/Reputable Apps" (App control) policy is active — it only runs signed, reputable executables, and this build is not signed yet. Solutions, in order:

1. **Manual allow:** open `Windows Security` → **Protection history** (or the **App control** page), find the block for `run.exe`, and click **Allow**.
2. **Disable App control:** if your Windows Security shows an App control page with an on/off switch, turn it off (this is only available in the Evaluation/Evaluate state; the Enforce state cannot be toggled).
3. **Managed/Enterprise case:** if the policy is deployed by your organization (MDM/Intune) or a management tool, ask your IT to add an exception or a signed build.
4. **Code signing (definitive fix):** sign the executable with a trusted code-signing certificate (e.g. Azure Trusted Signing or an OV/EV commercial certificate) so it runs everywhere:

   ```powershell
   signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td sha256 /a dist\run\run.exe
   iscc setup.iss
   ```

> On machines without such a policy (most Home editions with App control off) the installer runs without any extra steps.
> For quick development runs you can skip installation: `python run.py`.

### Rebuilding the installer (developers)

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm run.spec
iscc setup.iss
```

The output goes to `Output\NeganTransfer_Setup.exe`; place it under `releases/windows/` to publish.

---

## Running the app

On Linux:

```bash
./start.sh
# or:
python run.py
```

On Windows:

```powershell
python run.py
```

The server starts on `http://0.0.0.0:8000` (and, if certificates exist, `https://0.0.0.0:8443`).
Open the LAN URL printed in the terminal on any device on the same network.

> **Note:** on startup the server checks that ports 8000 (and 8443) are free; if a previous
> instance is still running it is killed automatically (no `address already in use` error).
> To stop, just press `Ctrl+C` — the server shuts down cleanly with a `Goodbye` message.

---

## Chunked upload with resume

Files are uploaded in 8MB chunks instead of a single multipart request. This gives you:

- **Precise progress:** per-chunk and total upload progress are shown in real time.
- **Resume:** if the connection drops or the browser closes, the upload continues from the last uploaded chunk instead of starting over from zero.
- **Cancel:** you can cancel any in-flight upload at any time.
- **Concurrency limit:** at most 3 uploads run at the same time to keep the connection stable.

---

## Access from phone (page not loading on mobile)

If the page does not open on your phone, or shows black, check the following:

1. **Same network (Wi-Fi):** the phone and the computer must be on the same Wi-Fi / LAN.
   Guest networks or mobile data (LTE/4G/5G) usually isolate devices from each other.

2. **Correct address:** use the exact LAN URL printed in the terminal
   (e.g. `http://192.168.1.10:8000`). The app auto-detects the best LAN IP, but if you are
   inside a VM, Docker, or behind a VPN, the printed address may be wrong. In that case use the
   host computer's real LAN IP.

3. **Firewall:** ports 8000 (and 8443 for HTTPS) must be open.

   - **UFW (most Ubuntu):**
     ```bash
     sudo ufw allow 8000/tcp
     sudo ufw allow 8443/tcp
     ```
   - **firewalld (Fedora/RHEL/CentOS):**
     ```bash
     sudo firewall-cmd --add-port=8000/tcp --permanent
     sudo firewall-cmd --add-port=8443/tcp --permanent
     sudo firewall-cmd --reload
     ```
   - **Arch / openSUSE:** open the ports via `iptables` or your firewall GUI.
   - **Windows:** allow port 8000 in Windows Defender Firewall.

4. **Browser cache:** if the page stays black, clear the cache or open it in Incognito mode.
   (The debug boot overlay now auto-removes itself so the page can never get stuck black.)

5. **HTTPS on mobile:** remote camera/screen requires HTTPS. On Android, install the root CA
   certificate from Settings (see HTTPS section).

---

## HTTPS and certificates

Self-signed certificates are generated automatically. For Android:

1. Open `http://<server-ip>:8000` on your phone.
2. Go to Settings > Install HTTPS Certificate.
3. Download and install the root CA certificate.
4. Now `https://<server-ip>:8443` works without browser warnings.

If `mkcert` is available, a more trusted certificate is generated:
```bash
# example on Ubuntu
sudo apt install -y mkcert libnss3-tools
mkcert -install
./start.sh
```

---

## CLI usage

```bash
# Connect to a server
./transfer-cli.py connect http://192.168.1.5:8000

# Send files
./transfer-cli.py send photo.jpg
./transfer-cli.py send ./my_folder/

# List available files
./transfer-cli.py list

# Download a file
./transfer-cli.py get photo.jpg

# Check server status
./transfer-cli.py status
```

---

## Troubleshooting

### Page is black on mobile
Clear browser cache or try incognito mode. The debug boot overlay now auto-removes itself.

### Files not showing
Ensure all devices are on the same network/Wi-Fi.
All signed-in devices share one common space: a file uploaded from your phone is visible
and downloadable on the computer (and vice versa). If a file does not appear right after
upload, refresh the page (real-time updates are pushed over WebSocket).

### HTTPS certificate warning
Install the root CA certificate from Settings > SSL Setup.

### Port change not applied
Restart the server after changing the port in Settings.

### Speed test not working
The download/upload speed test has been fixed and now works correctly.

---

## Security

Key security features:

- Path traversal protection
- XSS prevention (all user content escaped)
- CSRF protection on state-changing endpoints
- Rate limiting per IP
- Session-based authentication
- HTTPS support

---

## License

This project is open source. Created by NeganInShell.
