from django.conf import settings
from django.contrib.auth.forms import SetPasswordForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import BlogWriterInvite, User


def accept_blog_invite(request, token):
    invite = get_object_or_404(BlogWriterInvite, token=token)
    user = User.objects.filter(email__iexact=invite.email).first()
    valid = invite.is_valid() and user is not None

    if not valid:
        return render(
            request,
            "writers/accept_invite.html",
            {"valid": False, "invite": invite},
            status=410,
        )

    form = SetPasswordForm(user, request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        invite.used_at = timezone.now()
        invite.save(update_fields=["used_at"])
        # Send the writer to the React login page, then into the blog
        # section of the dashboard.
        return redirect(f"{settings.FRONTEND_URL}/login?next=/admin-dashboard")

    return render(
        request,
        "writers/accept_invite.html",
        {"valid": True, "form": form, "invite": invite},
    )
