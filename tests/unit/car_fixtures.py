"""Synthetic car-rental page and Apollo fixtures (shape of the 2026-12-01 spike, invented data)."""

from __future__ import annotations

CAR_URL = "https://cars.booking.com/my-booking/987654321?preflang=en-us"

CAR_TEXT = """Skip to main content
Car rental
Confirmed
Your car rental booking
Test Driver
driver@example.invalid
Booking number
1234567890
Alfa Romeo Stelvio
or similar
Automatic
4 doors
5 seats
Test Airport
On Airport - Desk in Terminal
Price includes Snow Chains
Supplied by Budget
What you need at pick-up
Pick-up and drop-off
Wed, Jan 27 · 10:00 PM
Test Airport
View pick-up instructions
5 days
Mon, Feb 1 · 6:30 PM
Test Airport
View drop-off instructions
Flight number
XX1234
Car price breakdown
Pay now
Car rental charge
€ 313.28
Booking reward
-€ 31.33
Total
Cancel Booking
Full refund if you cancel before:
Monday, January 25, 2027 · 3:59 PM
America/Indianapolis
"""

CAR_APOLLO = {
    "__typename": "CarReservation",
    "startDateTime": "2027-01-27T22:00:00.000+01:00",
    "endDateTime": "2027-02-01T18:30:00.000+01:00",
    "reservationStatus": "CONFIRMED",
    "bookingUrl": "https://cars.booking.com/my-booking/987654321?preflang=en-us",
    "price": {"__typename": "Price", "amount": 281.95, "currency": "EUR"},
    "pickUpLocation": {"city": "Testcity", "latitude": 45.5, "longitude": 8.5},
    "dropOffLocation": {"city": "Testcity", "latitude": 45.5, "longitude": 8.5},
    "product": {"carClass": "Premium", "name": "Alfa Romeo Stelvio", "supplier": "Budget"},
}
