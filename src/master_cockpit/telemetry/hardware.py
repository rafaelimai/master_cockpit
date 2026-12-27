from datetime import datetime, timezone

import psutil


def hardware_snapshot() -> dict:
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "cpu": {"logical_count": psutil.cpu_count(), "percent": psutil.cpu_percent(interval=None)},
        "memory": {"total_bytes": vm.total, "used_bytes": vm.used, "percent": vm.percent},
        "disk": {"path": "/", "total_bytes": disk.total, "used_bytes": disk.used, "percent": disk.percent},
        "gpu": {"status": "unknown", "reason": "NVML provider not configured"},
    }

