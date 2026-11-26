"""Room Booking Service (Lab 3 copy of Lab Assignment 2)."""

import json
import os
import time
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, model_validator

app = FastAPI(title="Campus Room Booking Service")

DATA_FILE = Path(__file__).with_name("booking_data.json")
# Artificial delay in seconds. Set BOOKING_DELAY=0.8 to make requests slow.
BOOKING_DELAY = float(os.environ.get("BOOKING_DELAY", "0"))

rooms = {}
bookings = {}
next_room_id = 1


class RoomCreate(BaseModel):
    building: str = Field(min_length=1)
    capacity: int = Field(gt=0)


class Room(BaseModel):
    room_id: int
    building: str
    capacity: int


class BookingCreate(BaseModel):
    room_id: int
    date: date
    start_hour: int = Field(ge=8, le=20)
    end_hour: int = Field(ge=8, le=20)
    purpose: str = Field(min_length=1)

    @model_validator(mode="after")
    def end_hour_is_later(self):
        if self.end_hour <= self.start_hour:
            raise ValueError("end hour must be greater than start hour")
        return self


class Booking(BaseModel):
    booking_id: str
    room_id: int
    date: date
    start_hour: int
    end_hour: int
    purpose: str


def hours_overlap(start_a, end_a, start_b, end_b):
    # 10-12 and 12-13 touch at 12, so they do not overlap.
    return start_a < end_b and start_b < end_a


def apply_delay():
    if BOOKING_DELAY > 0:
        time.sleep(BOOKING_DELAY)


def save_data():
    payload = {
        "next_room_id": next_room_id,
        "rooms": {str(k): v.model_dump(mode="json") for k, v in rooms.items()},
        "bookings": {k: v.model_dump(mode="json") for k, v in bookings.items()},
    }
    DATA_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_data():
    global next_room_id, rooms, bookings
    if not DATA_FILE.exists():
        return
    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    next_room_id = payload.get("next_room_id", 1)
    rooms = {
        int(room_id): Room(**room)
        for room_id, room in payload.get("rooms", {}).items()
    }
    bookings = {
        booking_id: Booking(**booking)
        for booking_id, booking in payload.get("bookings", {}).items()
    }


load_data()


@app.post("/rooms", response_model=Room, status_code=201)
def create_room(room: RoomCreate):
    global next_room_id
    apply_delay()
    saved_room = Room(
        room_id=next_room_id,
        building=room.building,
        capacity=room.capacity,
    )
    rooms[next_room_id] = saved_room
    next_room_id += 1
    save_data()
    return saved_room


@app.get("/rooms", response_model=list[Room])
def list_rooms():
    apply_delay()
    return list(rooms.values())


@app.get("/rooms/{room_id}", response_model=Room)
def get_room(room_id: int):
    apply_delay()
    room = rooms.get(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


@app.put("/bookings/{booking_id}", response_model=Booking)
def create_booking(booking_id: str, booking: BookingCreate, response: Response):
    apply_delay()
    new_booking = Booking(booking_id=booking_id, **booking.model_dump())
    saved_booking = bookings.get(booking_id)

    if saved_booking is not None:
        # Repeating the same request returns the booking that was already saved.
        if saved_booking == new_booking:
            return saved_booking
        raise HTTPException(
            status_code=409,
            detail="This booking id is already used with different details",
        )

    if booking.room_id not in rooms:
        raise HTTPException(status_code=404, detail="Room not found")

    for other in bookings.values():
        same_room_and_day = (
            other.room_id == booking.room_id and other.date == booking.date
        )
        if same_room_and_day and hours_overlap(
            booking.start_hour,
            booking.end_hour,
            other.start_hour,
            other.end_hour,
        ):
            raise HTTPException(
                status_code=409,
                detail="This booking overlaps another booking for the same room",
            )

    bookings[booking_id] = new_booking
    save_data()
    response.status_code = 201
    return new_booking


@app.get("/bookings", response_model=list[Booking])
def list_bookings():
    apply_delay()
    return list(bookings.values())


@app.get("/bookings/{booking_id}", response_model=Booking)
def get_booking(booking_id: str):
    apply_delay()
    booking = bookings.get(booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking
