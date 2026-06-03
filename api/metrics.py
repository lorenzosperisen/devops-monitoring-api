import psutil

def get_system_metrics() -> dict:
    virtual_mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    
    return {
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": virtual_mem.percent,
        "memory_used_gb": round(virtual_mem.used / (1024 ** 3), 2),
        "disk_percent": disk.percent
    }