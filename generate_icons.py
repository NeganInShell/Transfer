#!/usr/bin/env python3
import os
import struct
import zlib

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web')


def create_png(width, height, color_rgb):
    raw_data = b''
    for y in range(height):
        raw_data += b'\x00'
        for x in range(width):
            cx = x - width // 2
            cy = y - height // 2
            dist = (cx * cx + cy * cy) ** 0.5
            radius = width // 2 - 4
            if dist < radius:
                raw_data += bytes(color_rgb) + b'\xff'
            elif dist < radius + 2:
                raw_data += b'\xff\xff\xff\xc0'
            else:
                raw_data += b'\x00\x00\x00\x00'

    def chunk(chunk_type, data):
        c = chunk_type + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    compressed = zlib.compress(raw_data)

    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', compressed) + chunk(b'IEND', b'')


def main():
    icon_192 = create_png(192, 192, (89, 208, 255))
    icon_512 = create_png(512, 512, (89, 208, 255))

    with open(os.path.join(WEB_DIR, 'icon-192.png'), 'wb') as f:
        f.write(icon_192)
    with open(os.path.join(WEB_DIR, 'icon-512.png'), 'wb') as f:
        f.write(icon_512)

    print("PWA icons generated!")


if __name__ == '__main__':
    main()
