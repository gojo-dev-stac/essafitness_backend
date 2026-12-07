"""Small domain helpers shared by the API views."""

from .models import Booking


def _normalized(value) -> str:
    return str(value or "").strip().lower()


def link_guest_bookings(user, email: str = "") -> int:
    """Attach anonymous bookings with the user's email to their account.

    Guest bookings keep their contact address inside the JSON ``answers``
    payload, so matching happens in Python. That keeps the exact same logic
    working on SQLite today and on Supabase Postgres later.
    """

    target = _normalized(email or getattr(user, "email", ""))
    if not target:
        return 0

    guest_bookings = Booking.objects.filter(user__isnull=True)
    booking_ids = [
        booking.pk
        for booking in guest_bookings
        if _normalized(booking.answers.get("email")) == target
    ]

    if not booking_ids:
        return 0

    return Booking.objects.filter(pk__in=booking_ids).update(user=user)
