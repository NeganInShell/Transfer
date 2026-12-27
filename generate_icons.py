# ساخت آیکون‌های PNG برای PWA (بدون وابستگی خارجی؛ فقط کتابخانه استاندارد Python).
import struct
import zlib
from pathlib import Path


def _chunk(marker, data):
    return struct.pack(">I", len(data)) + marker + data + struct.pack(
        ">I", zlib.crc32(marker + data) & 0xFFFFFFFF
    )


def write_png(path: Path, size: int):
    # پس‌زمینه آبی تیره و حرف T سفید در وسط.
    bg = (8, 17, 29)
    fg = (89, 208, 255)
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")  # فیلتر هر خط = 0
        for x in range(size):
            # حاشیه روشن برای تشخیص آیکون در شبکه.
            if x < size * 0.08 or x >= size * 0.92 or y < size * 0.08 or y >= size * 0.92:
                pixel = (255, 255, 255)
            elif 0.35 * size <= x < 0.65 * size and 0.30 * size <= y < 0.70 * size:
                # ستون T
                pixel = fg
            elif 0.20 * size <= x < 0.80 * size and 0.30 * size <= y < 0.38 * size:
                # تیر بالای T
                pixel = fg
            else:
                pixel = bg
            row.extend(pixel)
        rows.append(bytes(row))
    raw = b"".join(rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(raw, level=6))
    png += _chunk(b"IEND", b"")
    path.write_bytes(png)


def main():
    web_dir = Path(__file__).resolve().parent / "web"
    write_png(web_dir / "icon-192.png", 192)
    write_png(web_dir / "icon-512.png", 512)


if __name__ == "__main__":
    main()
