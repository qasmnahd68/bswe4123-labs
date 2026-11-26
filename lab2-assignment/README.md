# Lab Assignment 2: Campus Room Booking Service

This is a small web service for booking rooms on campus. A room has an id, a building name, and a capacity. A booking stores which room is booked, the date, the start hour, the end hour, and the purpose. The service keeps rooms and bookings in memory. When the program stops, the data is gone.

## API design

Hours are whole hours. A booking must start at 8 or later and end at 20 or earlier. The end hour must be later than the start hour. Two bookings for the same room on the same day cannot overlap. Bookings that only touch, such as 10–12 and 12–13, are allowed.

| Operation | HTTP Method | URI | Request Body | Success Status Code | Error Status Codes |
| --- | --- | --- | --- | --- | --- |
| Create a room | POST | /rooms | building, capacity | 201 | 422 |
| List rooms | GET | /rooms | None | 200 | None |
| Get a room | GET | /rooms/{room_id} | None | 200 | 404, 422 |
| Create or retry a booking | PUT | /bookings/{booking_id} | room_id, date, start_hour, end_hour, purpose | 201 the first time, 200 if the same booking is sent again | 404, 409, 422 |
| List bookings | GET | /bookings | None | 200 | None |
| Get a booking | GET | /bookings/{booking_id} | None | 200 | 404 |

`PUT /bookings/{booking_id}` returns 404 when the room does not exist, 409 when the booking overlaps another booking or when the booking id is already used with different details, and 422 when the hours or other fields are invalid. `GET /rooms/{room_id}` returns 422 when the room id is not a number.

## How to run

Install the packages once:

```bash
py -m pip install fastapi uvicorn httpx
```

Start the service from the `lab2-assignment` folder:

```bash
py -m uvicorn main:app --reload
```

The service runs at http://127.0.0.1:8000. Open a second terminal in the same folder and run the client script:

```bash
py test_bookings.py
```

Restart the service before running the script again. The script expects empty storage.

## Client script output

This is the output from running `py test_bookings.py` while the service was running. `meeting-1` appears only once in the final list.

```text
Create a room
Status code: 201
{
  "room_id": 1,
  "building": "Science",
  "capacity": 40
}

Create a second room
Status code: 201
{
  "room_id": 2,
  "building": "Library",
  "capacity": 20
}

Create a room with invalid capacity
Status code: 422
{
  "detail": [
    {
      "type": "greater_than",
      "loc": [
        "body",
        "capacity"
      ],
      "msg": "Input should be greater than 0",
      "input": 0,
      "ctx": {
        "gt": 0
      }
    }
  ]
}

List rooms
Status code: 200
[
  {
    "room_id": 1,
    "building": "Science",
    "capacity": 40
  },
  {
    "room_id": 2,
    "building": "Library",
    "capacity": 20
  }
]

Get a room
Status code: 200
{
  "room_id": 1,
  "building": "Science",
  "capacity": 40
}

Get an unknown room
Status code: 404
{
  "detail": "Room not found"
}

Get a room with a non-numeric id
Status code: 422
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": [
        "path",
        "room_id"
      ],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "abc"
    }
  ]
}

Create a booking
Status code: 201
{
  "booking_id": "meeting-1",
  "room_id": 1,
  "date": "2026-11-26",
  "start_hour": 10,
  "end_hour": 12,
  "purpose": "Project meeting"
}

Send the same booking request again
Status code: 200
{
  "booking_id": "meeting-1",
  "room_id": 1,
  "date": "2026-11-26",
  "start_hour": 10,
  "end_hour": 12,
  "purpose": "Project meeting"
}

Send the same booking id with different details
Status code: 409
{
  "detail": "This booking id is already used with different details"
}

Create an adjacent booking
Status code: 201
{
  "booking_id": "meeting-2",
  "room_id": 1,
  "date": "2026-11-26",
  "start_hour": 12,
  "end_hour": 13,
  "purpose": "Seminar"
}

Create an overlapping booking
Status code: 409
{
  "detail": "This booking overlaps another booking for the same room"
}

Create a booking for an unknown room
Status code: 404
{
  "detail": "Room not found"
}

Create a booking before 8:00
Status code: 422
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": [
        "body",
        "start_hour"
      ],
      "msg": "Input should be greater than or equal to 8",
      "input": 7,
      "ctx": {
        "ge": 8
      }
    }
  ]
}

Create a booking after 20:00
Status code: 422
{
  "detail": [
    {
      "type": "less_than_equal",
      "loc": [
        "body",
        "end_hour"
      ],
      "msg": "Input should be less than or equal to 20",
      "input": 21,
      "ctx": {
        "le": 20
      }
    }
  ]
}

Create a booking with the end hour equal to the start hour
Status code: 422
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body"
      ],
      "msg": "Value error, end hour must be greater than start hour",
      "input": {
        "room_id": 1,
        "date": "2026-11-26",
        "start_hour": 10,
        "end_hour": 10,
        "purpose": "Project meeting"
      },
      "ctx": {
        "error": {}
      }
    }
  ]
}

Create a booking with the end hour before the start hour
Status code: 422
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body"
      ],
      "msg": "Value error, end hour must be greater than start hour",
      "input": {
        "room_id": 1,
        "date": "2026-11-26",
        "start_hour": 15,
        "end_hour": 12,
        "purpose": "Project meeting"
      },
      "ctx": {
        "error": {}
      }
    }
  ]
}

Create a booking from 8:00 to 9:00
Status code: 201
{
  "booking_id": "meeting-9",
  "room_id": 2,
  "date": "2026-11-26",
  "start_hour": 8,
  "end_hour": 9,
  "purpose": "Morning study"
}

Create a booking from 19:00 to 20:00
Status code: 201
{
  "booking_id": "meeting-10",
  "room_id": 2,
  "date": "2026-11-26",
  "start_hour": 19,
  "end_hour": 20,
  "purpose": "Evening study"
}

Book a different room at the same time
Status code: 201
{
  "booking_id": "meeting-11",
  "room_id": 2,
  "date": "2026-11-26",
  "start_hour": 10,
  "end_hour": 12,
  "purpose": "Study group"
}

Book the same room on another day
Status code: 201
{
  "booking_id": "meeting-12",
  "room_id": 1,
  "date": "2026-11-27",
  "start_hour": 10,
  "end_hour": 12,
  "purpose": "Next day meeting"
}

Get a booking
Status code: 200
{
  "booking_id": "meeting-1",
  "room_id": 1,
  "date": "2026-11-26",
  "start_hour": 10,
  "end_hour": 12,
  "purpose": "Project meeting"
}

Get an unknown booking
Status code: 404
{
  "detail": "Booking not found"
}

List bookings
Status code: 200
[
  {
    "booking_id": "meeting-1",
    "room_id": 1,
    "date": "2026-11-26",
    "start_hour": 10,
    "end_hour": 12,
    "purpose": "Project meeting"
  },
  {
    "booking_id": "meeting-2",
    "room_id": 1,
    "date": "2026-11-26",
    "start_hour": 12,
    "end_hour": 13,
    "purpose": "Seminar"
  },
  {
    "booking_id": "meeting-9",
    "room_id": 2,
    "date": "2026-11-26",
    "start_hour": 8,
    "end_hour": 9,
    "purpose": "Morning study"
  },
  {
    "booking_id": "meeting-10",
    "room_id": 2,
    "date": "2026-11-26",
    "start_hour": 19,
    "end_hour": 20,
    "purpose": "Evening study"
  },
  {
    "booking_id": "meeting-11",
    "room_id": 2,
    "date": "2026-11-26",
    "start_hour": 10,
    "end_hour": 12,
    "purpose": "Study group"
  },
  {
    "booking_id": "meeting-12",
    "room_id": 1,
    "date": "2026-11-27",
    "start_hour": 10,
    "end_hour": 12,
    "purpose": "Next day meeting"
  }
]
```

## Idempotency

A booking is created with PUT, and the client chooses the booking id. The id is part of the address, for example `PUT /bookings/meeting-1`. If that request is sent again with the same room, date, hours, and purpose, the service finds the saved booking and returns it with status 200. It does not create a second booking. If the same id is sent with different details, the service returns 409 because that id already belongs to another booking.
