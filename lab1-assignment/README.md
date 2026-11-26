# Lab Assignment 1: Is the Service Up, Slow or Down?

This service starts from the Lab 1 info service. `/info` returns the computer name and the server time. Adding `delay` makes `/info` wait before it answers. `/health` returns `{"status": "ok"}` and `uptime`, the seconds since that copy started. Set `HEALTH_DELAY` to make `/health` wait.

The monitor checks three copies and prints whether each one is up, slow, or down.

## Run the three services

Install the packages once:

```bash
py -m pip install fastapi uvicorn httpx
```

Open three terminals in the `lab1-assignment` folder:

```bash
py -m uvicorn service:app --host 127.0.0.1 --port 8001
py -m uvicorn service:app --host 127.0.0.1 --port 8002
py -m uvicorn service:app --host 127.0.0.1 --port 8003
```

To make one copy slow, stop it and start it again with `HEALTH_DELAY` set to `0.8`. In PowerShell:

```powershell
$env:HEALTH_DELAY = "0.8"
py -m uvicorn service:app --host 127.0.0.1 --port 8003
```

That copy waits 0.8 seconds before it answers `/health`.

## Run the monitor

```bash
py monitor.py
```

It checks all three services every 2 seconds and prints one line. Press Ctrl+C to stop it.

A service is UP when it answers within 500 ms. The line includes that time. It is SLOW when the answer takes more than 500 ms. The final monitor marks a service DOWN only after 3 failed checks in a row. Before that, the line says `1/3 failed` or `2/3 failed`. A later answer sets the count back to zero.

## Step 3: one-minute check (immediate DOWN)

For this run the monitor marked DOWN on the first failed check. The three services started with no delay. During the minute, port 8002 was stopped and started again. Port 8003 was then stopped and started again with `HEALTH_DELAY` set to `0.8`.

```text
8001 UP 42ms | 8002 UP 41ms | 8003 UP 40ms
8001 UP 3ms | 8002 UP 3ms | 8003 UP 2ms
8001 UP 6ms | 8002 UP 5ms | 8003 UP 5ms
8001 UP 6ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 7ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 6ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 3ms | 8002 UP 3ms | 8003 UP 2ms
8001 UP 2ms | 8002 DOWN | 8003 UP 2ms
8001 UP 4ms | 8002 DOWN | 8003 UP 3ms
8001 UP 4ms | 8002 DOWN | 8003 UP 3ms
8001 UP 4ms | 8002 DOWN | 8003 UP 3ms
8001 UP 5ms | 8002 DOWN | 8003 UP 4ms
8001 UP 4ms | 8002 UP 25ms | 8003 UP 2ms
8001 UP 6ms | 8002 UP 5ms | 8003 UP 3ms
8001 UP 4ms | 8002 UP 5ms | 8003 UP 3ms
8001 UP 4ms | 8002 UP 5ms | 8003 UP 4ms
8001 UP 5ms | 8002 UP 7ms | 8003 UP 8ms
8001 UP 9ms | 8002 UP 7ms | 8003 DOWN
8001 UP 6ms | 8002 UP 5ms | 8003 SLOW 1349ms
8001 UP 7ms | 8002 UP 8ms | 8003 SLOW 807ms
8001 UP 3ms | 8002 UP 2ms | 8003 SLOW 803ms
8001 UP 7ms | 8002 UP 6ms | 8003 SLOW 804ms
8001 UP 6ms | 8002 UP 5ms | 8003 SLOW 806ms
8001 UP 5ms | 8002 UP 4ms | 8003 SLOW 805ms
8001 UP 4ms | 8002 UP 3ms | 8003 SLOW 804ms
8001 UP 6ms | 8002 UP 5ms | 8003 SLOW 805ms
8001 UP 5ms | 8002 UP 4ms | 8003 SLOW 806ms
8001 UP 6ms | 8002 UP 6ms | 8003 SLOW 806ms
8001 UP 2ms | 8002 UP 2ms | 8003 SLOW 804ms
8001 UP 5ms | 8002 UP 4ms | 8003 SLOW 805ms
8001 UP 3ms | 8002 UP 2ms | 8003 SLOW 803ms
8001 UP 5ms | 8002 UP 5ms | 8003 SLOW 803ms
```

The first lines are UP, mostly in a few milliseconds. When port 8002 stops, the next line says DOWN at once. It stays DOWN until that service starts again, then UP returns. When port 8003 is restarted with the delay, one line says DOWN while it starts, then SLOW at about 800 ms. Ports 8001 and 8002 stay UP on those lines.

## Failed checks and timeouts

The timeout is 2 seconds. The slow copy waits 0.8 seconds, so the monitor must wait longer than that or the slow copy would look DOWN. Three failed checks are required. The checks are 2 seconds apart, so one missed answer is not called DOWN.

A shorter timeout finds a dead service sooner, but a slow service can be reported as DOWN. A longer timeout lets a slow service answer, but a dead service makes that check wait longer.

Fewer failed checks report DOWN sooner, but a short problem looks like a crash. More failed checks avoid false DOWN reports, but a service that has really stopped stays unmarked for longer.

## Step 4: three failed checks before DOWN

The monitor was changed so DOWN needs 3 failed checks in a row. Port 8002 was stopped briefly and started again, then stopped for longer and started again. Port 8003 was then started with the 0.8 second wait.

```text
8001 UP 6ms | 8002 UP 6ms | 8003 UP 5ms
8001 UP 2ms | 8002 UP 2ms | 8003 UP 2ms
8001 UP 5ms | 8002 UP 4ms | 8003 UP 5ms
8001 UP 5ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 3ms | 8002 UP 2ms | 8003 UP 2ms
8001 UP 4ms | 8002 1/3 failed | 8003 UP 3ms
8001 UP 4ms | 8002 SLOW 1052ms | 8003 UP 4ms
8001 UP 4ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 4ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 6ms | 8002 UP 4ms | 8003 UP 5ms
8001 UP 5ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 4ms | 8002 1/3 failed | 8003 UP 3ms
8001 UP 4ms | 8002 2/3 failed | 8003 UP 3ms
8001 UP 5ms | 8002 DOWN | 8003 UP 4ms
8001 UP 4ms | 8002 SLOW 1570ms | 8003 UP 4ms
8001 UP 5ms | 8002 UP 5ms | 8003 UP 4ms
8001 UP 5ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 5ms | 8002 UP 4ms | 8003 UP 4ms
8001 UP 4ms | 8002 UP 4ms | 8003 UP 3ms
8001 UP 4ms | 8002 UP 3ms | 8003 SLOW 2345ms
8001 UP 3ms | 8002 UP 4ms | 8003 SLOW 805ms
8001 UP 4ms | 8002 UP 4ms | 8003 SLOW 806ms
8001 UP 4ms | 8002 UP 4ms | 8003 SLOW 805ms
8001 UP 4ms | 8002 UP 4ms | 8003 SLOW 805ms
8001 UP 4ms | 8002 UP 4ms | 8003 SLOW 806ms
8001 UP 3ms | 8002 UP 2ms | 8003 SLOW 805ms
```

The short stop prints `1/3 failed`, then SLOW/UP. It does not print DOWN. The longer stop prints `1/3 failed`, `2/3 failed`, then DOWN. After restart, the first answer is SLOW, then UP again. Port 8003 then says SLOW at about 805 ms. The final `monitor.py` keeps this three-failure rule.
