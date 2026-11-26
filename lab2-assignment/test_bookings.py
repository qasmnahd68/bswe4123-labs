import json

import httpx

BASE_URL = "http://127.0.0.1:8000"


def send(description, method, url, body=None):
    try:
        response = httpx.request(method, BASE_URL + url, json=body)
    except httpx.ConnectError:
        print("Could not connect to the service. Start it, then run this script again.")
        raise

    print(description)
    print("Status code:", response.status_code)
    if response.content:
        print(json.dumps(response.json(), indent=2))
    print()
    return response


room = send(
    "Create a room",
    "POST",
    "/rooms",
    {"building": "Science", "capacity": 40},
)
room_id = room.json()["room_id"]

other_room = send(
    "Create a second room",
    "POST",
    "/rooms",
    {"building": "Library", "capacity": 20},
)
other_room_id = other_room.json()["room_id"]

send(
    "Create a room with invalid capacity",
    "POST",
    "/rooms",
    {"building": "Science", "capacity": 0},
)

send("List rooms", "GET", "/rooms")
send("Get a room", "GET", f"/rooms/{room_id}")
send("Get an unknown room", "GET", "/rooms/999")
send("Get a room with a non-numeric id", "GET", "/rooms/abc")

booking = {
    "room_id": room_id,
    "date": "2026-11-26",
    "start_hour": 10,
    "end_hour": 12,
    "purpose": "Project meeting",
}

send("Create a booking", "PUT", "/bookings/meeting-1", booking)
send("Send the same booking request again", "PUT", "/bookings/meeting-1", booking)

changed_booking = dict(booking)
changed_booking["purpose"] = "Different meeting"
send(
    "Send the same booking id with different details",
    "PUT",
    "/bookings/meeting-1",
    changed_booking,
)

adjacent_booking = dict(booking)
adjacent_booking["start_hour"] = 12
adjacent_booking["end_hour"] = 13
adjacent_booking["purpose"] = "Seminar"
send("Create an adjacent booking", "PUT", "/bookings/meeting-2", adjacent_booking)

overlapping_booking = dict(booking)
overlapping_booking["start_hour"] = 11
overlapping_booking["end_hour"] = 13
overlapping_booking["purpose"] = "Workshop"
send("Create an overlapping booking", "PUT", "/bookings/meeting-3", overlapping_booking)

unknown_room_booking = dict(booking)
unknown_room_booking["room_id"] = 999
send(
    "Create a booking for an unknown room",
    "PUT",
    "/bookings/meeting-4",
    unknown_room_booking,
)

too_early = dict(booking)
too_early["start_hour"] = 7
too_early["end_hour"] = 9
send("Create a booking before 8:00", "PUT", "/bookings/meeting-5", too_early)

too_late = dict(booking)
too_late["start_hour"] = 18
too_late["end_hour"] = 21
send("Create a booking after 20:00", "PUT", "/bookings/meeting-6", too_late)

equal_hours = dict(booking)
equal_hours["start_hour"] = 10
equal_hours["end_hour"] = 10
send(
    "Create a booking with the end hour equal to the start hour",
    "PUT",
    "/bookings/meeting-7",
    equal_hours,
)

backwards_hours = dict(booking)
backwards_hours["start_hour"] = 15
backwards_hours["end_hour"] = 12
send(
    "Create a booking with the end hour before the start hour",
    "PUT",
    "/bookings/meeting-8",
    backwards_hours,
)

opening_hours = dict(booking)
opening_hours["room_id"] = other_room_id
opening_hours["start_hour"] = 8
opening_hours["end_hour"] = 9
opening_hours["purpose"] = "Morning study"
send("Create a booking from 8:00 to 9:00", "PUT", "/bookings/meeting-9", opening_hours)

closing_hours = dict(booking)
closing_hours["room_id"] = other_room_id
closing_hours["start_hour"] = 19
closing_hours["end_hour"] = 20
closing_hours["purpose"] = "Evening study"
send("Create a booking from 19:00 to 20:00", "PUT", "/bookings/meeting-10", closing_hours)

other_room_booking = dict(booking)
other_room_booking["room_id"] = other_room_id
other_room_booking["purpose"] = "Study group"
send(
    "Book a different room at the same time",
    "PUT",
    "/bookings/meeting-11",
    other_room_booking,
)

next_day_booking = dict(booking)
next_day_booking["date"] = "2026-11-27"
next_day_booking["purpose"] = "Next day meeting"
send("Book the same room on another day", "PUT", "/bookings/meeting-12", next_day_booking)

send("Get a booking", "GET", "/bookings/meeting-1")
send("Get an unknown booking", "GET", "/bookings/missing")
send("List bookings", "GET", "/bookings")
