from rest_framework.permissions import BasePermission

BLOG_PERMISSIONS = (
    "api.view_blogpost",
    "api.add_blogpost",
    "api.change_blogpost",
    "api.delete_blogpost",
)


class IsSuperUser(BasePermission):
    """Only full site admins may manage bookings, users and writers."""

    message = "Only site administrators can do that."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_superuser)


class IsBlogEditor(BasePermission):
    """Superusers and staff writers who may create/edit blog posts only."""

    message = "You do not have access to the blog editor."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_staff):
            return False
        if user.is_superuser:
            return True
        return any(user.has_perm(code) for code in BLOG_PERMISSIONS)
