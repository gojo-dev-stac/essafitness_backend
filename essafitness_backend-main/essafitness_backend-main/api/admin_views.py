"""Staff-only endpoints that power the custom React admin dashboard."""

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.emails import send_blog_writer_invite
from accounts.invites import build_invite_link, create_blog_writer_invite
from accounts.models import BlogWriterInvite

from .models import BlogPost, Booking, Service
from .permissions import IsBlogEditor, IsSuperUser
from .serializers import (
    AdminBookingSerializer,
    AdminUserSerializer,
    BlogPostAdminSerializer,
    BlogWriterInviteSerializer,
)

User = get_user_model()

logger = logging.getLogger(__name__)


class AdminBookingListView(APIView):
    """All bookings, grouped by service, for the custom dashboard."""

    permission_classes = [IsSuperUser]

    def get(self, request):
        service_id = request.query_params.get("service")

        bookings = Booking.objects.select_related("service", "user")
        if service_id:
            bookings = bookings.filter(service_id=service_id)

        services = Service.objects.all()
        payload = AdminBookingSerializer(bookings, many=True).data

        return Response(
            {
                "bookings": payload,
                "services": [
                    {
                        "id": service.id,
                        "name": service.name,
                        "count": service.bookings.count(),
                    }
                    for service in services
                ],
                "total": Booking.objects.count(),
            }
        )


class AdminBookingDetailView(APIView):
    """Delete a single booking from the dashboard."""

    permission_classes = [IsSuperUser]

    def delete(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)
        booking.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminBookingConfirmView(APIView):
    """Confirm a pending booking so the customer sees it immediately."""

    permission_classes = [IsSuperUser]

    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk)

        if booking.status != Booking.Status.CONFIRMED:
            booking.status = Booking.Status.CONFIRMED
            booking.save(update_fields=["status"])

        return Response(
            AdminBookingSerializer(
                booking, context={"request": request}
            ).data
        )


class AdminSendEmailView(APIView):
    """Send a message to a customer using the configured SMTP backend."""

    permission_classes = [IsSuperUser]

    def post(self, request):
        booking = None
        booking_id = request.data.get("booking_id")

        if booking_id:
            booking = get_object_or_404(Booking, pk=booking_id)

        recipient = str(request.data.get("to") or "").strip()
        if not recipient and booking is not None:
            recipient = str(
                booking.answers.get("email")
                or (booking.user.email if booking.user else "")
            ).strip()

        subject = str(request.data.get("subject") or "").strip()
        message = str(request.data.get("message") or "").strip()

        if booking is not None and not subject:
            subject = f"Your Essa Fitness booking #{booking.pk}"

        if not recipient:
            return Response(
                {"detail": "A recipient email address is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_email(recipient)
        except ValidationError:
            return Response(
                {"detail": "That email address is not valid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not subject or not message:
            return Response(
                {"detail": "Subject and message are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if booking is not None:
            message = (
                f"{message}\n\n"
                f"---\n"
                f"Booking #{booking.pk} — {booking.service.name}\n"
                f"Requested on {booking.created_at:%d %b %Y}"
            )

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [recipient],
                fail_silently=False,
            )
        except Exception as exc:  # noqa: BLE001 - surface SMTP errors to the admin
            logger.exception("Admin email to %s failed", recipient)
            return Response(
                {
                    "detail": (
                        "The email could not be sent. Check the SMTP settings "
                        f"in .env ({exc.__class__.__name__})."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "detail": f"Email sent to {recipient}.",
                "recipient": recipient,
            }
        )


class AdminPostListView(APIView):
    """List and create blog posts for admins and invited writers."""

    permission_classes = [IsBlogEditor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        posts = BlogPost.objects.select_related("author")
        if not request.user.is_superuser:
            posts = posts.filter(author=request.user)

        serializer = BlogPostAdminSerializer(
            posts, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request):
        serializer = BlogPostAdminSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        post = serializer.save(author=request.user)
        return Response(
            BlogPostAdminSerializer(post, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class AdminPostDetailView(APIView):
    """Read, update or delete a single blog post."""

    permission_classes = [IsBlogEditor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self, request, pk):
        post = get_object_or_404(BlogPost, pk=pk)
        if not request.user.is_superuser and post.author_id != request.user.pk:
            return None
        return post

    def get(self, request, pk):
        post = self.get_object(request, pk)
        if post is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(
            BlogPostAdminSerializer(post, context={"request": request}).data
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk, partial=False):
        post = self.get_object(request, pk)
        if post is None:
            return Response(status=status.HTTP_404_NOT_FOUND)

        serializer = BlogPostAdminSerializer(
            post,
            data=request.data,
            partial=partial,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        # Writers may create and edit posts, but only admins may delete them.
        if not request.user.is_superuser:
            return Response(
                {"detail": "Writers cannot delete posts."},
                status=status.HTTP_403_FORBIDDEN,
            )
        post = self.get_object(request, pk)
        if post is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminWritersView(APIView):
    """List blog writer invitations and send new ones."""

    permission_classes = [IsSuperUser]

    def get(self, request):
        invites = BlogWriterInvite.objects.select_related(
            "invited_by"
        ).all()[:200]
        serializer = BlogWriterInviteSerializer(
            invites, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        if not email:
            return Response(
                {"detail": "An email address is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {"detail": "That email address is not valid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invite = create_blog_writer_invite(email, invited_by=request.user)
        link = build_invite_link(invite)
        sent = send_blog_writer_invite(email, link)

        if not sent:
            logger.warning("Writer invite email failed for %s", email)

        return Response(
            {
                "id": invite.id,
                "email": invite.email,
                "status": "pending",
                "invite_link": link,
                "email_sent": sent,
                "detail": (
                    f"Invitation email sent to {email}."
                    if sent
                    else "Saved. Email could not be sent — copy the invite link."
                ),
            },
            status=status.HTTP_201_CREATED,
        )


class AdminUserListView(APIView):
    """List every registered account for user management."""

    permission_classes = [IsSuperUser]

    def get(self, request):
        users = User.objects.all().order_by("-date_joined")
        return Response(AdminUserSerializer(users, many=True).data)


class AdminUserDetailView(APIView):
    """Delete a registered account."""

    permission_classes = [IsSuperUser]

    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.pk == request.user.pk:
            return Response(
                {"detail": "You cannot delete your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_superuser:
            return Response(
                {"detail": "Superuser accounts cannot be deleted here."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminUserBlockView(APIView):
    """Block or unblock a registered account."""

    permission_classes = [IsSuperUser]

    def post(self, request, pk, action):
        user = get_object_or_404(User, pk=pk)

        if user.pk == request.user.pk:
            return Response(
                {"detail": "You cannot block your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_superuser:
            return Response(
                {"detail": "Superuser accounts cannot be blocked here."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        blocked = action == "block"
        user.is_active = not blocked
        user.save(update_fields=["is_active"])

        # Drop any active token so a blocked user is signed out immediately.
        if blocked:
            from rest_framework.authtoken.models import Token

            Token.objects.filter(user=user).delete()

        return Response(AdminUserSerializer(user).data)
