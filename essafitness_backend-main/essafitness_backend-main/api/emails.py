import json
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _format_answers(answers):
    return json.dumps(answers, indent=2, ensure_ascii=False)


def _send(subject, body, recipients):
    try:
        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            recipients,
            fail_silently=False,
        )
        return True
    except Exception:
        # A mail outage should never lose a booking; log it for follow-up.
        logger.exception("Failed to send booking email to %s", recipients)
        return False


def send_booking_confirmation(booking, recipient_email, recipient_name=""):
    """Confirmation email for the visitor who made the booking."""
    greeting = f"Hi {recipient_name}," if recipient_name else "Hi,"
    body = (
        f"{greeting}\n\n"
        f"Thanks for booking {booking.service.name}. We have received your "
        f"request and will confirm the details shortly.\n\n"
        f"Booking reference: #{booking.pk}\n"
        f"Status: {booking.get_status_display()}\n\n"
        f"Your answers:\n{_format_answers(booking.answers)}\n\n"
        f"If anything looks wrong, just reply to this email.\n\n"
        f"— {settings.SITE_DOMAIN}"
    )
    return _send(
        f"Booking received: {booking.service.name} (#{booking.pk})",
        body,
        [recipient_email],
    )


def send_booking_admin_notification(booking, recipient_email, recipient_name=""):
    """Internal notification for the site admin."""
    body = (
        f"New booking received for {booking.service.name}.\n\n"
        f"Booking reference: #{booking.pk}\n"
        f"Status: {booking.get_status_display()}\n"
        f"User: {booking.user.email if booking.user else 'anonymous'}\n"
        f"Contact email: {recipient_email}\n"
        f"Name: {recipient_name or 'not provided'}\n"
        f"Created: {booking.created_at.isoformat()}\n\n"
        f"Answers:\n{_format_answers(booking.answers)}"
    )
    return _send(
        f"New booking: {booking.service.name} (#{booking.pk})",
        body,
        [settings.ADMIN_EMAIL],
    )


def send_booking_emails(booking, recipient_email, recipient_name=""):
    """Send both the visitor confirmation and the admin notification."""
    confirmation = send_booking_confirmation(
        booking, recipient_email, recipient_name
    )
    notification = send_booking_admin_notification(
        booking, recipient_email, recipient_name
    )
    return confirmation, notification
