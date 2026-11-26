"""Lab 1 - a tiny service that tells who answered and when."""

import os
import socket
import time
from datetime import datetime, timezone

from fastapi import FastAPI

app = FastAPI(title="Lab 1 Info Service")

start_time = time.time()
# Set HEALTH_DELAY=0.8 when starting one copy to make /health answer slowly.
health_delay = float(os.environ.get("HEALTH_DELAY", "0"))


@app.get("/info")
def info(delay: float = 0.0):
    """Return the host name and the server's clock.

    delay: seconds to wait before answering (used to simulate a slow server).
    """
    if delay > 0:
        time.sleep(delay)
    return {
        "host": socket.gethostname(),
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health():
    if health_delay > 0:
        time.sleep(health_delay)
    seconds_since_start = round(time.time() - start_time, 2)
    return {"status": "ok", "uptime": seconds_since_start}
