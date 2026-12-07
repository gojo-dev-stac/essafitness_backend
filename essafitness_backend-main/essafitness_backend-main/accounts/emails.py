import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_blog_writer_invite(email, invite_link):
    """Email a blog writer their one-time password setup link."""
    subject = "You're invited to write for Essa Fitness"
    body = (
        "Hi,\n\n"
        "You have been invited to write blog posts for Essa Fitness.\n\n"
        f"Set your password here: {invite_link}\n\n"
        "The link is valid for 7 days and can be used once. After setting "
        "your password you can log in to the writer area to create and edit "
        "blog posts.\n\n"
        f"— {settings.SITE_DOMAIN}"
    )

    try:
        send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception("Failed to send blog writer invite to %s", email)
        return False
