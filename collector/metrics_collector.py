import psutil
import pandas as pd
import time
import os
from datetime import datetime, timezone

DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'metrics.csv')

def collect_metrics() -> dict:
    net = psutil.net_io_counters()
    return {
        'timestamp':   datetime.now(timezone.utc).isoformat(),
        'cpu':         round(psutil.cpu_percent(interval=1), 2),
        'memory':      round(psutil.virtual_memory().percent, 2),
        'disk':        round(psutil.disk_usage('/').percent, 2),
        'net_sent_mb': round(net.bytes_sent / 1024 / 1024, 2),
        'net_recv_mb': round(net.bytes_recv / 1024 / 1024, 2),
    }

def run_collector(interval: int = 5):
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    write_header = not os.path.exists(DATA_PATH)
    print("[OverloadShield] Metrics collector started.")
    while True:
        row = collect_metrics()
        pd.DataFrame([row]).to_csv(DATA_PATH, mode='a', header=write_header, index=False)
        write_header = False
        print(f"  [{row['timestamp']}] CPU={row['cpu']}% | MEM={row['memory']}% | DISK={row['disk']}%")
        time.sleep(interval)

if __name__ == '__main__':
    run_collector()
