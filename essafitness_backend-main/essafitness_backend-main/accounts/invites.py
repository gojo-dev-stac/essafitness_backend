from django.conf import settings
from django.contrib.auth.models import Group, Permission

from .models import BlogWriterInvite, User

BLOG_WRITER_GROUP = "Blog Writers"


def ensure_blog_writer_group():
    """Group limited to blog post management in the admin."""
    group, _ = Group.objects.get_or_create(name=BLOG_WRITER_GROUP)
    permissions = Permission.objects.filter(
        content_type__app_label="api",
        codename__in=["view_blogpost", "add_blogpost", "change_blogpost"],
    )
    group.permissions.set(permissions)
    return group


def create_blog_writer_invite(email, invited_by=None):
    """Grant a staff account with blog-only permissions and create an invite."""
    email = User.objects.normalize_email(email.strip()).lower()
    group = ensure_blog_writer_group()

    user, created = User.objects.get_or_create(
        email=email,
        defaults={"is_staff": True, "is_active": True},
    )

    if not user.is_superuser:
        user.is_staff = True
        user.is_active = True
        if created or not user.has_usable_password():
            user.set_unusable_password()
        user.save()
        user.groups.add(group)

    return BlogWriterInvite.objects.create(email=email, invited_by=invited_by)


def build_invite_link(invite):
    # The invite page is a React route, so the link always lives on the
    # frontend origin (www domain on Plesk), never the API origin.
    return f"{settings.FRONTEND_URL}/writer-invite/{invite.token}/"
