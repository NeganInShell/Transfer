import socket
import struct


def _is_private_lan(ip: str) -> bool:
    if not ip or ip.startswith("127.") or ip.startswith("169.254."):
        return False
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    try:
        a, b = int(parts[0]), int(parts[1])
    except ValueError:
        return False
    if a == 10:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    if a == 192 and b == 168:
        return True
    return False


def _enumerate_ipv4() -> list[str]:
    """Return all local IPv4 addresses (deduplicated, order preserved)."""
    addrs: list[str] = []
    # Linux / macOS: SIOCGIFCONF via ioctl (no extra dependency)
    try:
        import fcntl
        import array

        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        max_possible = 128
        raw = array.array("B", b"\0" * (max_possible * 32))
        outbytes = struct.unpack(
            "iL",
            fcntl.ioctl(
                s.fileno(),
                0x8912,  # SIOCGIFCONF
                struct.pack("iL", max_possible * 32, raw.bufferinfo()[1]),
            ),
        )[0]
        namestr = raw.tobytes()
        for i in range(0, outbytes, 40):
            addrs.append(socket.inet_ntoa(namestr[i + 20 : i + 24]))
        s.close()
    except Exception:
        pass
    # Fallback / Windows: psutil
    if not addrs:
        try:
            import psutil

            for _name, ifaddrs in psutil.net_if_addrs().items():
                for addr in ifaddrs:
                    if addr.family == socket.AF_INET:
                        addrs.append(addr.address)
        except Exception:
            pass
    seen: set[str] = set()
    unique: list[str] = []
    for a in addrs:
        if a not in seen:
            seen.add(a)
            unique.append(a)
    return unique


def get_local_ip() -> str:
    """Best-effort detection of the LAN IP the phone should connect to.

    Primary method asks the kernel which source IP it would use to reach the
    public internet. That is the egress interface (WiFi/LAN) the phone shares,
    so it is almost always the correct address for other devices on the network.
    Falls back to enumerating interfaces and preferring a private IPv4 address.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and _is_private_lan(ip):
            return ip
    except Exception:
        pass

    for ip in _enumerate_ipv4():
        if _is_private_lan(ip):
            return ip
    for ip in _enumerate_ipv4():
        if not ip.startswith("127."):
            return ip
    return "127.0.0.1"
