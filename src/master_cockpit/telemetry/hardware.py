from datetime import datetime, timezone
import subprocess

import psutil


def hardware_snapshot() -> dict:
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "cpu": {"logical_count": psutil.cpu_count(), "percent": psutil.cpu_percent(interval=None)},
        "memory": {"total_bytes": vm.total, "used_bytes": vm.used, "percent": vm.percent},
        "disk": {"path": "/", "total_bytes": disk.total, "used_bytes": disk.used, "percent": disk.percent},
        "gpu": gpu_snapshot(),
    }


def gpu_snapshot() -> dict:
    """Obtém telemetria NVIDIA sem exigir uma dependência Python no Cockpit."""
    query = 'index,name,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw'
    try:
        result = subprocess.run(
            ['nvidia-smi', f'--query-gpu={query}', '--format=csv,noheader,nounits'],
            capture_output=True, text=True, timeout=2, check=True)
    except (FileNotFoundError, subprocess.SubprocessError, OSError) as exc:
        return {"status": "unknown", "reason": f"nvidia-smi unavailable: {type(exc).__name__}"}
    devices = []
    for line in result.stdout.splitlines():
        values = [part.strip() for part in line.split(',')]
        if len(values) != 7:
            continue
        index, name, total, used, util, temp, power = values
        devices.append({
            "index": int(index), "name": name,
            "memory_total_bytes": int(float(total) * 1024 * 1024),
            "memory_used_bytes": int(float(used) * 1024 * 1024),
            "utilization_percent": float(util), "temperature_celsius": float(temp),
            "power_watts": float(power),
        })
    if not devices:
        return {"status": "unknown", "reason": "nvidia-smi returned no GPUs"}
    return {"status": "ready", "count": len(devices), "devices": devices}

