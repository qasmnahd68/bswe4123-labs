# Lab Assignment 3: The Exam Scheduler Service

## 1. Project Description

This assignment has two services. The Room Booking Service stores rooms and bookings. The Exam Scheduler Service receives an exam request, finds the smallest free room that fits the students, and books that room through the Room Booking Service.

The scheduler must tolerate short outages and slow answers. It retries failed calls with exponential backoff. The same exam id must not create two bookings.

## 2. How to Run

Install the packages once:

```bash
py -m pip install fastapi uvicorn httpx
```

Open a terminal in the `lab3-assignment` folder and start the Room Booking Service on port 8001:

```powershell
$env:BOOKING_DELAY = "0"
py -m uvicorn room_booking:app --host 127.0.0.1 --port 8001
```

Open a second terminal in the same folder and start the Exam Scheduler Service on port 8002:

```powershell
$env:ROOM_BOOKING_URL = "http://127.0.0.1:8001"
$env:REQUEST_TIMEOUT = "2.0"
$env:MAX_RETRIES = "3"
py -m uvicorn exam_scheduler:app --host 127.0.0.1 --port 8002
```

Create a few rooms, then schedule an exam:

```powershell
py -c "import httpx; print(httpx.post('http://127.0.0.1:8001/rooms', json={'building':'A','capacity':20}, trust_env=False).json())"
py -c "import httpx; print(httpx.post('http://127.0.0.1:8001/rooms', json={'building':'B','capacity':40}, trust_env=False).json())"
py -c "import httpx; print(httpx.post('http://127.0.0.1:8002/exams', json={'exam_id':'exam-1','course_code':'BSWE4123','exam_date':'2026-12-01','start_hour':10,'end_hour':12,'students':25}, trust_env=False).json())"
```

## 3. Configuration

| Variable | Service | Meaning | Default |
| --- | --- | --- | --- |
| `ROOM_BOOKING_URL` | Exam Scheduler | Base URL of the Room Booking Service | `http://127.0.0.1:8001` |
| `REQUEST_TIMEOUT` | Exam Scheduler | HTTP timeout per call, in seconds | `2.0` |
| `MAX_RETRIES` | Exam Scheduler | Extra attempts after the first try | `3` |
| `BOOKING_DELAY` | Room Booking | Artificial delay before each answer, in seconds | `0` |

`GET /config` on the Exam Scheduler returns the values currently in use:

```text
{"ROOM_BOOKING_URL":"http://127.0.0.1:8001","REQUEST_TIMEOUT":2.0,"MAX_RETRIES":3}
```

Ports used in this lab: Room Booking `8001`, Exam Scheduler `8002`.

## 4. Exam Scheduling

`POST /exams` asks the Room Booking Service for rooms and bookings. It keeps rooms whose capacity is large enough, sorts them from smallest to largest, skips rooms that already have an overlapping booking, and books the first free room.

If that booking returns 409 because the room became busy, the scheduler tries the next suitable room. It does not retry the same conflicting booking request.

Status codes:

- `201` when a new booking is confirmed
- `200` when the same exam was already booked
- `409` when no free room is large enough, or the exam id already exists with different details
- `503` when the Room Booking Service stays unavailable after retries
- `422` when the exam request is invalid

## 5. Retry Test

The Room Booking Service was stopped while `POST /exams` for `exam-retry-3` was running. The scheduler retried with exponential backoff. The Room Booking Service was started again during those retries. The request then succeeded, and a repeated identical request did not create a second booking.

Scheduler log:

```text
Attempt 1 failed: timeout. Waiting 0.5s before retry.
Attempt 2 failed: timeout. Waiting 1.0s before retry.
Attempt 3 succeeded.
INFO:     127.0.0.1:63749 - "POST /exams HTTP/1.1" 201 Created
INFO:     127.0.0.1:63758 - "POST /exams HTTP/1.1" 200 OK
```

Final response: `201` with room `{"room_id":1,"building":"A","capacity":20}`. The repeated request returned `200` with the same room. `GET /bookings` showed one booking for `exam-retry-3`.

On this Windows setup, a stopped service often appears as a timeout rather than an immediate connection error. Both cases are retried. HTTP 404 and 409 are never retried.

## 6. Idempotency

The scheduler uses the exam id as the booking id in `PUT /bookings/{booking_id}`. Retries send the same booking id and the same body. The booking purpose includes the course code and the student count, for example `Exam BSWE4123 (15 students)`.

Before choosing a room, the scheduler checks whether that booking id already exists. If it does, and the details match, it returns the existing room. If the same exam id is sent again with a different student count, the scheduler returns 409 instead of reusing a room that may be too small. The Room Booking Service also returns the saved booking when the same `PUT` is repeated.

Rooms and bookings are saved in `booking_data.json` when the booking service runs, so a restart does not wipe them during this lab. That file is created at runtime and is not part of the submitted source files. Without persistence, an in-memory-only service would lose bookings after a restart, and duplicate protection would not survive a restart.

## 7. Delay and Timeout Experiment

`MAX_RETRIES` was `3` in every run. Total time was measured with `time.perf_counter()` around `POST /exams`.

| Experiment | Service delay (s) | Request timeout (s) | Max retries | HTTP status | Total response time (s) | Observation |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.2 | 1.0 | 3 | 201 | 1.902 | Delay stayed under the timeout, so each call succeeded without retries. |
| 2 | 0.8 | 1.0 | 3 | 201 | 4.286 | Still under the timeout, but each call waited longer, so the total time grew. |
| 3 | 1.5 | 0.5 | 3 | 503 | 6.587 | Delay was longer than the timeout. Every attempt timed out, backoff ran, then the scheduler returned 503. |

A short timeout fails fast, but a slow healthy service can look unavailable. A longer timeout gives slow services time to answer, but a dead service makes the client wait longer on each attempt.

Retries help when the booking service is restarting or briefly slow. They also add waiting time because of timeouts and backoff delays.

A timeout does not prove that the booking failed on the server. The server may have finished the work after the client stopped waiting. That is why the booking id must stay stable and why an identical retry must reuse the existing booking.

## 8. Conclusion

The scheduler books the smallest free room that fits the exam. Retries with exponential backoff recover from short outages. A stable booking id prevents duplicate bookings. Delay and timeout settings change both success and total waiting time, so they need to be chosen together.
