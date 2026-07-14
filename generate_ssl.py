#!/usr/bin/env python3
import os
import shutil
import socket
import subprocess

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
CERT_DIR = os.path.join(PROJECT_ROOT, 'storage', 'certs')
WEB_DIR = os.path.join(PROJECT_ROOT, 'web')
CERT_FILE = os.path.join(CERT_DIR, 'server.pem')
KEY_FILE = os.path.join(CERT_DIR, 'server.key')
CA_FILE = os.path.join(CERT_DIR, 'rootCA.pem')
WEB_CA_FILE = os.path.join(WEB_DIR, 'rootCA.pem')


def get_local_ip():
    try:
        from server.network import get_local_ip as _get
        return _get()
    except Exception:
        pass
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def generate_certificates():
    os.makedirs(CERT_DIR, exist_ok=True)

    if shutil.which('mkcert'):
        ip = get_local_ip()
        print("Using mkcert to generate trusted certificate...")
        print(f"Adding IP: {ip}")

        subprocess.run([
            'mkcert', '-cert-file', CERT_FILE, '-key-file', KEY_FILE,
            'localhost', '127.0.0.1', ip, '*.local',
        ], check=True)

        ca_path = subprocess.check_output(['mkcert', '-CAROOT'], text=True).strip()
        root_ca = os.path.join(ca_path, 'rootCA.pem')
        if os.path.exists(root_ca):
            shutil.copy2(root_ca, CA_FILE)
            shutil.copy2(root_ca, WEB_CA_FILE)
            print("Root CA copied to web directory for Android install.")
    else:
        ip = get_local_ip()
        print("mkcert not found. Generating self-signed certificate (browser warning possible)...")
        ext_file = os.path.join(CERT_DIR, 'ext.cnf')
        with open(ext_file, 'w') as f:
            f.write('[req]\ndistinguished_name = req_dn\nx509_extensions = v3_req\nprompt = no\n\n')
            f.write('[req_dn]\nCN = Transfer\nO = NeganTransfer\n\n')
            f.write('[v3_req]\n')
            f.write(f'subjectAltName = DNS:localhost, IP:127.0.0.1, IP:{ip}\n')
        subprocess.run([
            'openssl', 'req', '-x509', '-newkey', 'rsa:2048',
            '-keyout', KEY_FILE, '-out', CERT_FILE,
            '-days', '3650', '-nodes',
            '-config', ext_file,
        ], check=True)

    print(f"Certificate: {CERT_FILE}")
    print(f"Key: {KEY_FILE}")
    print("Done!")


if __name__ == '__main__':
    generate_certificates()
