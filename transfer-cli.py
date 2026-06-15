#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


def get_server_url():
    config_file = Path.home() / '.transfer-cli.json'
    if config_file.exists():
        try:
            data = json.loads(config_file.read_text())
            return data.get('server', 'http://localhost:8000')
        except Exception:
            pass
    return 'http://localhost:8000'


def save_server_url(url):
    config_file = Path.home() / '.transfer-cli.json'
    config_file.write_text(json.dumps({'server': url}))


def api_get(path, server_url=None):
    url = f"{server_url or get_server_url()}{path}"
    try:
        req = Request(url)
        with urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except URLError as e:
        print(f"Error: Cannot connect to server - {e}")
        sys.exit(1)


def api_post(path, data, server_url=None):
    url = f"{server_url or get_server_url()}{path}"
    try:
        payload = json.dumps(data).encode('utf-8')
        req = Request(url, data=payload, headers={'Content-Type': 'application/json'})
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except URLError as e:
        print(f"Error: {e}")
        sys.exit(1)


def upload_file(filepath, server_url=None):
    import mimetypes
    import uuid

    filepath = Path(filepath)
    if not filepath.exists():
        print(f"Error: File not found: {filepath}")
        return False

    url = f"{server_url or get_server_url()}/upload"
    boundary = uuid.uuid4().hex
    filename = filepath.name
    filesize = filepath.stat().st_size

    print(f"Uploading: {filename} ({format_size(filesize)})")

    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

    header = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="relativePath"\r\n\r\n'
        f'{filename}\r\n'
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f'Content-Type: {content_type}\r\n\r\n'
    ).encode()

    footer = f'\r\n--{boundary}--\r\n'.encode()

    class _StreamBody:
        def __init__(self, header, filepath, footer, filesize):
            self._header = header
            self._filepath = filepath
            self._footer = footer
            self._total = len(header) + filesize + len(footer)
            self._sent = 0

        def __len__(self):
            return self._total

        def read(self, size=-1):
            if self._sent >= self._total:
                return b''
            remaining = self._total - self._sent
            to_read = size if size > 0 else remaining

            if self._sent < len(self._header):
                chunk = self._header[self._sent:self._sent + to_read]
                self._sent += len(chunk)
                return chunk

            header_end = len(self._header)
            file_end = header_end + os.path.getsize(self._filepath)
            if self._sent < file_end:
                file_offset = self._sent - header_end
                read_size = min(to_read, file_end - self._sent)
                with open(self._filepath, 'rb') as f:
                    f.seek(file_offset)
                    chunk = f.read(read_size)
                self._sent += len(chunk)
                return chunk

            if self._sent < self._total:
                footer_offset = self._sent - file_end
                chunk = self._footer[footer_offset:footer_offset + to_read]
                self._sent += len(chunk)
                return chunk

            return b''

    body = _StreamBody(header, filepath, footer, filesize)

    req = Request(url, data=body, headers={
        'Content-Type': f'multipart/form-data; boundary={boundary}',
        'Content-Length': str(body._total),
    })

    try:
        with urlopen(req, timeout=600) as resp:
            result = json.loads(resp.read())
            if result.get('status') == 'ok':
                print(f"✓ Uploaded: {filename}")
                return True
            else:
                print(f"✗ Failed: {filename}")
                return False
    except URLError as e:
        print(f"✗ Error uploading: {e}")
        return False


def upload_dir(dirpath, server_url=None):
    dirpath = Path(dirpath)
    if not dirpath.is_dir():
        print(f"Error: Not a directory: {dirpath}")
        return

    files = list(dirpath.rglob('*'))
    files = [f for f in files if f.is_file()]
    total = len(files)

    print(f"Uploading {total} files from {dirpath}")

    success = 0
    for i, filepath in enumerate(files, 1):
        print(f"\n[{i}/{total}]", end=' ')
        if upload_file(filepath, server_url):
            success += 1

    print(f"\n\nDone: {success}/{total} files uploaded")


def list_files(server_url=None):
    data = api_get('/files', server_url)
    total = 0
    for category, files in data.items():
        if files:
            print(f"\n{category.upper()} ({len(files)}):")
            for f in files:
                print(f"  {f['name']} ({format_size(f['size'])})")
                total += 1
    if total == 0:
        print("No files found.")
    else:
        print(f"\nTotal: {total} files")


def download_file(filename, output=None, server_url=None):
    url = f"{server_url or get_server_url()}/download/{quote(filename, safe='')}"

    try:
        req = Request(url)
        with urlopen(req, timeout=300) as resp:
            if resp.status == 200:
                outpath = output or filename
                with open(outpath, 'wb') as f:
                    total = int(resp.headers.get('Content-Length', 0))
                    downloaded = 0
                    while True:
                        chunk = resp.read(8192)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            pct = (downloaded / total) * 100
                            print(f"\rDownloading: {pct:.1f}%", end='', flush=True)
                print(f"\n✓ Downloaded: {outpath}")
                return True
    except URLError as e:
        print(f"✗ Error downloading: {e}")
        return False


def server_status(server_url=None):
    try:
        data = api_get('/health', server_url)
        print(f"Server: {data.get('app', 'Unknown')}")
        print(f"Status: {data.get('status', 'Unknown')}")
        print(f"Author: {data.get('author', 'Unknown')}")
    except Exception:
        print("Server is not running.")


def connect(url):
    save_server_url(url)
    print(f"Connected to: {url}")
    server_status(url)


def format_size(size):
    if size < 1024:
        return f"{size} B"
    for unit in ['KB', 'MB', 'GB']:
        size /= 1024
        if size < 1024:
            return f"{size:.1f} {unit}"
    return f"{size:.1f} TB"


def main():
    parser = argparse.ArgumentParser(
        description='Transfer CLI - File transfer tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  transfer connect http://192.168.1.5:8000
  transfer send photo.jpg
  transfer send ./my_folder/
  transfer list
  transfer get photo.jpg
  transfer status
        """
    )
    subparsers = parser.add_subparsers(dest='command')

    connect_parser = subparsers.add_parser('connect', help='Connect to a server')
    connect_parser.add_argument('url', help='Server URL')

    send_parser = subparsers.add_parser('send', help='Send file or folder')
    send_parser.add_argument('path', help='File or folder path')

    subparsers.add_parser('list', help='List available files')

    get_parser = subparsers.add_parser('get', help='Download a file')
    get_parser.add_argument('filename', help='File to download')
    get_parser.add_argument('-o', '--output', help='Output path')

    subparsers.add_parser('status', help='Check server status')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    if args.command == 'connect':
        connect(args.url)
    elif args.command == 'send':
        path = Path(args.path)
        if path.is_dir():
            upload_dir(path)
        elif path.is_file():
            upload_file(path)
        else:
            print(f"Error: {args.path} not found")
    elif args.command == 'list':
        list_files()
    elif args.command == 'get':
        download_file(args.filename, args.output)
    elif args.command == 'status':
        server_status()


if __name__ == '__main__':
    main()
