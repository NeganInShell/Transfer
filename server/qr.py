from contextlib import suppress
from io import BytesIO

import qrcode
import qrcode.image.svg


def show_qr_ascii(data: str) -> None:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.ERROR_CORRECT_L,
        box_size=1,
        border=1,
    )
    qr.add_data(data)
    qr.make(fit=True)
    with suppress(Exception):
        qr.print_ascii(invert=True)


def build_qr_svg(data: str) -> str:
    image = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage)
    buffer = BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode('utf-8')


def create_and_show_qr(qr_url: str) -> None:
    show_qr_ascii(qr_url)
