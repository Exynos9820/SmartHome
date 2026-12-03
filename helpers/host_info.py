import psutil
import shutil
from typing import Dict

def get_stats() -> Dict:
    memory_stats = psutil.virtual_memory()
    disk_stats = shutil.disk_usage("/")
    health: Dict = {
        "cpu_pct": psutil.cpu_percent(),
        "total_ram_gb": memory_stats.total/1e9,
        "free_ram_gb": memory_stats.available/1e9,
        "total_disk_gb": disk_stats.total/1e9,
        "free_disk_gb": disk_stats.free/1e9
    }
    return health
