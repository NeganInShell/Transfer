import platform
from typing import Any

try:
    import psutil
except ImportError:
    psutil = None


def get_cpu_info() -> dict[str, Any]:
    info = {
        'brand': 'Unknown',
        'cores_physical': 0,
        'cores_logical': 0,
        'usage_percent': 0.0,
        'frequency_mhz': 0.0,
    }
    if psutil is None:
        return info
    try:
        info['cores_physical'] = psutil.cpu_count(logical=False) or 0
        info['cores_logical'] = psutil.cpu_count(logical=True) or 0
        info['usage_percent'] = psutil.cpu_percent(interval=0.1)
        freq = psutil.cpu_freq()
        if isinstance(freq, list):
            # Some platforms report per-CPU frequencies as a list.
            freq = freq[0] if freq else None
        if freq is not None:
            info['frequency_mhz'] = freq.current
        info['brand'] = platform.processor() or _guess_cpu_brand()
    except Exception:
        pass
    return info


def _guess_cpu_brand() -> str:
    system = platform.system()
    try:
        if system == 'Linux':
            with open('/proc/cpuinfo') as f:
                for line in f:
                    if line.strip().startswith('model name'):
                        return line.split(':', 1)[1].strip()
        elif system == 'Windows':
            return platform.processor()
        elif system == 'Darwin':
            import subprocess
            result = subprocess.run(
                ['sysctl', '-n', 'machdep.cpu.brand_string'],
                capture_output=True, text=True, timeout=5,
            )
            return result.stdout.strip()
    except Exception:
        pass
    return platform.machine()


def get_memory_info() -> dict[str, Any]:
    info = {
        'total_gb': 0.0,
        'available_gb': 0.0,
        'used_percent': 0.0,
    }
    if psutil is None:
        return info
    try:
        mem = psutil.virtual_memory()
        info['total_gb'] = round(mem.total / (1024**3), 2)
        info['available_gb'] = round(mem.available / (1024**3), 2)
        info['used_percent'] = mem.percent
    except Exception:
        pass
    return info


def get_disk_info() -> list[dict[str, Any]]:
    disks = []
    if psutil is None:
        return disks
    try:
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    'device': part.device,
                    'mountpoint': part.mountpoint,
                    'fstype': part.fstype,
                    'total_gb': round(usage.total / (1024**3), 2),
                    'used_gb': round(usage.used / (1024**3), 2),
                    'free_gb': round(usage.free / (1024**3), 2),
                    'used_percent': usage.percent,
                })
            except (PermissionError, OSError):
                continue
    except Exception:
        pass
    return disks


def get_network_info() -> dict[str, Any]:
    info = {
        'hostname': platform.node(),
        'ip': 'Unknown',
        'mac': 'Unknown',
        'interfaces': [],
    }
    try:
        from .network import get_local_ip
        info['ip'] = get_local_ip()
    except Exception:
        pass
    if psutil is not None:
        try:
            addrs = psutil.net_if_addrs()
            for iface_name, addr_list in addrs.items():
                iface_data = {'name': iface_name, 'addresses': []}
                for addr in addr_list:
                    addr_info = {'family': str(addr.family), 'address': addr.address}
                    if addr.broadcast:
                        addr_info['broadcast'] = addr.broadcast
                    iface_data['addresses'].append(addr_info)
                    if addr.family.name == 'AF_LINK' and addr.address:
                        info['mac'] = addr.address
                info['interfaces'].append(iface_data)
        except Exception:
            pass
    return info


def get_system_info() -> dict[str, Any]:
    info: dict[str, Any] = {
        'os': platform.system(),
        'os_version': platform.version(),
        'os_release': platform.release(),
        'architecture': platform.machine(),
        'python_version': platform.python_version(),
    }
    if psutil is not None:
        try:
            import time as _time
            boot_time = psutil.boot_time()
            info['uptime_seconds'] = int(_time.time() - boot_time)
        except Exception:
            pass
    return info


def get_battery_info() -> dict[str, Any]:
    info = {
        'present': False,
        'percent': 0,
        'charging': False,
        'time_left_seconds': 0,
    }
    if psutil is None:
        return info
    try:
        battery = psutil.sensors_battery()
        if battery:
            info['present'] = True
            info['percent'] = battery.percent
            info['charging'] = battery.power_plugged
            if battery.secsleft and battery.secsleft > 0:
                info['time_left_seconds'] = battery.secsleft
    except Exception:
        pass
    return info


def get_gpu_info() -> dict[str, Any]:
    info = {
        'available': False,
        'devices': [],
    }
    import subprocess
    try:
        system = platform.system()
        if system == 'Linux':
            result = subprocess.run(['lspci'], capture_output=True, text=True, timeout=5)
            for line in result.stdout.split('\n'):
                if 'VGA' in line or '3D' in line or 'Display' in line:
                    info['available'] = True
                    info['devices'].append({'description': line.strip()})
        elif system == 'Windows':
            result = subprocess.run(
                ['wmic', 'path', 'win32_videocontroller', 'get', 'name'],
                capture_output=True, text=True, timeout=5,
            )
            for line in result.stdout.strip().split('\n'):
                line = line.strip()
                if line and line != 'Name':
                    info['available'] = True
                    info['devices'].append({'description': line})
        elif system == 'Darwin':
            result = subprocess.run(
                ['system_profiler', 'SPDisplaysDataType'],
                capture_output=True, text=True, timeout=10,
            )
            for line in result.stdout.split('\n'):
                if 'Chipset Model' in line or 'Chip Model' in line:
                    info['available'] = True
                    info['devices'].append({'description': line.strip()})
    except (subprocess.TimeoutExpired, Exception):
        pass
    return info


def get_full_hardware_info() -> dict[str, Any]:
    return {
        'system': get_system_info(),
        'cpu': get_cpu_info(),
        'memory': get_memory_info(),
        'disks': get_disk_info(),
        'network': get_network_info(),
        'battery': get_battery_info(),
        'gpu': get_gpu_info(),
    }
