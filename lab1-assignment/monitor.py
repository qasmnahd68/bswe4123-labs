import time
from concurrent.futures import ThreadPoolExecutor

import httpx

SERVICES = [
    ("8001", "http://127.0.0.1:8001/health"),
    ("8002", "http://127.0.0.1:8002/health"),
    ("8003", "http://127.0.0.1:8003/health"),
]

# Longer than the 0.8 second slow copy, so that copy can answer.
TIMEOUT = 2.0
SLOW_MS = 500
INTERVAL = 2
FAILURES_BEFORE_DOWN = 3

# Ignore the system proxy so a local check is not delayed.
client = httpx.Client(timeout=TIMEOUT, trust_env=False)
failed_checks = {name: 0 for name, _ in SERVICES}


def check_service(url):
    started = time.perf_counter()
    try:
        response = client.get(url)
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        if response.status_code == 200:
            return elapsed_ms
    except httpx.HTTPError:
        return None
    return None


def describe(name, elapsed_ms):
    if elapsed_ms is not None:
        failed_checks[name] = 0
        if elapsed_ms > SLOW_MS:
            return f"{name} SLOW {elapsed_ms}ms"
        return f"{name} UP {elapsed_ms}ms"

    failed_checks[name] += 1
    # One missed check is not enough to call the service DOWN.
    if failed_checks[name] >= FAILURES_BEFORE_DOWN:
        return f"{name} DOWN"
    return f"{name} {failed_checks[name]}/{FAILURES_BEFORE_DOWN} failed"


def check_all():
    # Check the three services together so a slow one does not hold up the others.
    with ThreadPoolExecutor(max_workers=3) as pool:
        checks = [pool.submit(check_service, url) for _, url in SERVICES]
        parts = [
            describe(name, check.result())
            for (name, _), check in zip(SERVICES, checks)
        ]
    print(" | ".join(parts), flush=True)


if __name__ == "__main__":
    try:
        while True:
            started = time.perf_counter()
            check_all()
            remaining = INTERVAL - (time.perf_counter() - started)
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
