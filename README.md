# Transfer

Fast local network file transfer between phones, laptops, and desktop computers.

Created by **NeganInShell**

> **Warning**: This application is designed for local network use only. Do not expose it to the public internet.

## Features

- Upload/download files and folders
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
- Folder sync mode
- Chat between devices
- Network speed test
- Remote camera/screen viewing
- Document preview (PDF, text, code)
- Keyboard shortcuts
- Speed limits for upload/download
- PWA support

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Install

```bash
./install.sh
```

Or manually:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run

```bash
./start.sh
```

Or:

```bash
python run.py
```

The server starts on `http://0.0.0.0:8000` by default. Open the LAN URL shown in the terminal on any device on the same network.

## HTTPS

Self-signed certificates are generated automatically. For Android, install the root CA certificate:

1. Open `http://<server-ip>:8000` on your phone
2. Go to Settings > Install HTTPS Certificate
3. Download and install the root CA certificate
4. Now `https://<server-ip>:8443` works without browser warnings

## CLI Usage

```bash
# Connect to a server
./transfer connect http://192.168.1.5:8000

# Send files
./transfer send photo.jpg
./transfer send ./my_folder/

# List available files
./transfer list

# Download a file
./transfer get photo.jpg

# Check server status
./transfer status
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+1-5` | Navigate to sections |
| `Ctrl+F` | Search files |
| `Ctrl+U` | Open file picker |
| `Escape` | Close modal |
| `/` | Quick search |

## Development

### Run Tests

```bash
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

### Lint

```bash
pip install ruff
ruff check server/ tests/
```

### Project Structure

```
transfer/
├── server/              # Python backend (aiohttp)
│   ├── main.py          # Routes and server startup
│   ├── handler.py       # File operations
│   ├── auth.py          # Session management
│   ├── config.py        # Configuration
│   ├── hardware.py      # Hardware detection
│   ├── security.py      # CSRF and rate limiting
│   ├── websocket.py     # Real-time communication
│   └── services/        # Chat, sync, discovery, clients, settings
├── web/                 # Frontend (HTML/CSS/JS)
│   ├── index.html       # Main page
│   ├── app.js           # Application logic
│   ├── style.css        # Themes and styles
│   └── translations.js  # Multi-language support
├── tests/               # Test suite
├── transfer-cli.py      # CLI companion tool
├── pyproject.toml       # Project configuration
├── SECURITY.md          # Security policy
└── requirements.txt     # Python dependencies
```

## Security

See [SECURITY.md](SECURITY.md) for the security policy and threat model.

Key security features:
- Path traversal protection
- XSS prevention (all user content escaped)
- CSRF protection on state-changing endpoints
- Rate limiting per IP
- Session-based authentication
- HTTPS support

## Troubleshooting

### Page is black on mobile
Clear browser cache or try incognito mode.

### Files not showing
Ensure all devices are on the same network/Wi-Fi.

### HTTPS certificate warning
Install the root CA certificate from Settings > SSL Setup.

### Port change not applied
Restart the server after changing the port in Settings.

## License

This project is open source. Created by NeganInShell.
