"""Exam Scheduler Service — books a room for an exam through the Room Booking Service."""

import os
import time
from datetime import date

import httpx
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, model_validator

app = FastAPI(title="Exam Scheduler Service")

ROOM_BOOKING_URL = os.environ.get("ROOM_BOOKING_URL", "http://127.0.0.1:8001").rstrip("/")
REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", "2.0"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))

if REQUEST_TIMEOUT <= 0:
    raise ValueError("REQUEST_TIMEOUT must be greater than 0")
if MAX_RETRIES < 0:
    raise ValueError("MAX_RETRIES must be 0 or greater")


class ExamCreate(BaseModel):
    exam_id: str = Field(min_length=1)
    course_code: str = Field(min_length=1)
    exam_date: date
    start_hour: int = Field(ge=8, le=20)
    end_hour: int = Field(ge=8, le=20)
    students: int = Field(gt=0)

    @model_validator(mode="after")
    def end_hour_is_later(self):
        if self.end_hour <= self.start_hour:
            raise ValueError("end hour must be greater than start hour")
        return self


def hours_overlap(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a


def exam_purpose(course_code: str, students: int) -> str:
    # Student count is part of the purpose so a later request with more
    # students cannot reuse a room that is too small.
    return f"Exam {course_code} ({students} students)"


def booking_matches_exam(booking: dict, exam: ExamCreate) -> bool:
    return (
        booking["date"] == exam.exam_date.isoformat()
        and booking["start_hour"] == exam.start_hour
        and booking["end_hour"] == exam.end_hour
        and booking["purpose"] == exam_purpose(exam.course_code, exam.students)
    )


def request_with_retry(method: str, path: str, json_body=None):
    """Call the Room Booking Service. Retry timeouts, connection errors, and 5xx."""
    url = f"{ROOM_BOOKING_URL}{path}"
    last_error = None
    # Attempt 1 is the first try. Later attempts are retries.
    total_attempts = MAX_RETRIES + 1

    for attempt in range(1, total_attempts + 1):
        try:
            with httpx.Client(timeout=REQUEST_TIMEOUT, trust_env=False) as client:
                response = client.request(method, url, json=json_body)
        except httpx.TimeoutException:
            reason = "timeout"
        except httpx.ConnectError:
            reason = "connection error"
        else:
            if response.status_code >= 500:
                reason = f"HTTP {response.status_code}"
            else:
                # 2xx and 4xx (including 404 and 409): do not retry.
                if attempt > 1:
                    print(f"Attempt {attempt} succeeded.", flush=True)
                return response

        last_error = reason
        if attempt == total_attempts:
            print(
                f"Attempt {attempt} failed: {reason}. No more retries.",
                flush=True,
            )
            break

        # Exponential backoff: 0.5s, 1s, 2s, ...
        wait_seconds = 0.5 * (2 ** (attempt - 1))
        print(
            f"Attempt {attempt} failed: {reason}. "
            f"Waiting {wait_seconds}s before retry.",
            flush=True,
        )
        time.sleep(wait_seconds)

    raise HTTPException(
        status_code=503,
        detail=f"Room Booking Service unavailable ({last_error})",
    )


def room_is_free(room_id: int, exam: ExamCreate, all_bookings: list) -> bool:
    for booking in all_bookings:
        if booking["room_id"] != room_id:
            continue
        if booking["date"] != exam.exam_date.isoformat():
            continue
        if hours_overlap(
            exam.start_hour,
            exam.end_hour,
            booking["start_hour"],
            booking["end_hour"],
        ):
            return False
    return True


@app.get("/config")
def get_config():
    return {
        "ROOM_BOOKING_URL": ROOM_BOOKING_URL,
        "REQUEST_TIMEOUT": REQUEST_TIMEOUT,
        "MAX_RETRIES": MAX_RETRIES,
    }


@app.post("/exams", status_code=201)
def schedule_exam(exam: ExamCreate, response: Response):
    booking_id = exam.exam_id

    # If this exam was already booked, return that room. Do not book again.
    existing = request_with_retry("GET", f"/bookings/{booking_id}")
    if existing.status_code == 200:
        booking = existing.json()
        if not booking_matches_exam(booking, exam):
            raise HTTPException(
                status_code=409,
                detail="This exam id is already used with different details",
            )
        room_response = request_with_retry("GET", f"/rooms/{booking['room_id']}")
        if room_response.status_code != 200:
            raise HTTPException(status_code=503, detail="Booked room could not be loaded")
        room = room_response.json()
        if room["capacity"] < exam.students:
            raise HTTPException(
                status_code=409,
                detail="This exam id is already used with different details",
            )
        response.status_code = 200
        return room
    if existing.status_code != 404:
        raise HTTPException(
            status_code=503,
            detail=f"Unexpected booking lookup status {existing.status_code}",
        )

    rooms_response = request_with_retry("GET", "/rooms")
    if rooms_response.status_code != 200:
        raise HTTPException(status_code=503, detail="Could not list rooms")
    rooms = rooms_response.json()

    # Smallest room that still fits the students comes first.
    suitable = sorted(
        [room for room in rooms if room["capacity"] >= exam.students],
        key=lambda room: (room["capacity"], room["room_id"]),
    )
    if not suitable:
        raise HTTPException(status_code=409, detail="No room has enough capacity")

    bookings_response = request_with_retry("GET", "/bookings")
    if bookings_response.status_code != 200:
        raise HTTPException(status_code=503, detail="Could not list bookings")
    all_bookings = bookings_response.json()

    body = {
        "room_id": None,
        "date": exam.exam_date.isoformat(),
        "start_hour": exam.start_hour,
        "end_hour": exam.end_hour,
        "purpose": exam_purpose(exam.course_code, exam.students),
    }

    for room in suitable:
        if not room_is_free(room["room_id"], exam, all_bookings):
            continue

        body["room_id"] = room["room_id"]
        booked = request_with_retry("PUT", f"/bookings/{booking_id}", json_body=body)

        if booked.status_code in (200, 201):
            return room

        if booked.status_code == 409:
            # Room became busy, or this booking id was taken. Try another room
            # only when the conflict is about the room being occupied.
            detail = ""
            try:
                detail = str(booked.json().get("detail", ""))
            except Exception:
                pass
            if "overlaps" in detail.lower():
                continue
            raise HTTPException(status_code=409, detail=detail or "Booking conflict")

        if booked.status_code == 404:
            # Room disappeared; try the next one.
            continue

        raise HTTPException(
            status_code=503,
            detail=f"Unexpected booking status {booked.status_code}",
        )

    raise HTTPException(status_code=409, detail="No free room has enough capacity")
