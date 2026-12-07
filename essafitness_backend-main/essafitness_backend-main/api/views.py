from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BlogWriterInvite

from .emails import send_booking_emails
from .models import BlogPost, Booking, Service
from .services import link_guest_bookings
from .serializers import (
    BlogPostDetailSerializer,
    BlogPostListSerializer,
    BookingCreateSerializer,
    BookingMeSerializer,
    RegisterSerializer,
    ServiceSerializer,
    UserSerializer,
)


class HomeView(APIView):
    """Small landing payload so the frontend can prove the API works."""

    def get(self, request):
        return Response(
            {
                "app": "Essa Fitness",
                "domain": settings.SITE_DOMAIN,
                "message": "Django API is running. Welcome!",
            }
        )


class HealthView(APIView):
    """Health probe used by Docker and the frontend status badge."""

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "time": timezone.now().isoformat(),
            }
        )


class ContactMessageView(APIView):
    """Minimal contact endpoint the frontend form posts to."""

    def post(self, request):
        name = str(request.data.get("name", "")).strip()
        email = str(request.data.get("email", "")).strip()
        message = str(request.data.get("message", "")).strip()

        if not name or not email or not message:
            return Response(
                {"detail": "name, email and message are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Placeholder: wire this to email or a model when the real flow lands.
        return Response(
            {"detail": "Message received. We will get back to you soon."},
            status=status.HTTP_201_CREATED,
        )


class ServiceListView(generics.ListAPIView):
    """Public list of bookable services."""

    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]


class BookingCreateView(generics.CreateAPIView):
    """Create a booking for authenticated or anonymous visitors."""

    queryset = Service.objects.all()
    serializer_class = BookingCreateSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = serializer.save()

        send_booking_emails(
            booking,
            recipient_email=serializer.booking_email,
            recipient_name=serializer.booking_name,
        )

        return Response(
            {
                "id": booking.id,
                "service": booking.service_id,
                "answers": booking.answers,
                "status": booking.status,
                "created_at": booking.created_at,
                "detail": "Booking received. A confirmation email is on its way.",
            },
            status=status.HTTP_201_CREATED,
        )


class MyBookingsView(generics.ListAPIView):
    """Bookings belonging to the logged-in user."""

    serializer_class = BookingMeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related(
            "service"
        )


class BlogPostListView(generics.ListAPIView):
    """Published blog posts."""

    serializer_class = BlogPostListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return BlogPost.objects.filter(
            status=BlogPost.Status.PUBLISHED
        ).select_related("author")


class BlogPostDetailView(generics.RetrieveAPIView):
    serializer_class = BlogPostDetailSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return BlogPost.objects.filter(
            status=BlogPost.Status.PUBLISHED
        ).select_related("author")


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Pick up any guest bookings made with this email before signing up.
        link_guest_bookings(user)
        token = Token.objects.create(user=user)
        return Response(
            {"token": token.key, "user": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")

        user = authenticate(request, email=email, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user.is_active:
            return Response(
                {"detail": "This account has been blocked."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Attach guest bookings that used this account's email address.
        link_guest_bookings(user)

        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "user": UserSerializer(user).data})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        link_guest_bookings(request.user)
        return Response(UserSerializer(request.user).data)


class WriterInviteView(APIView):
    """Read and accept a blog writer invitation from the React app."""

    permission_classes = [AllowAny]

    def _lookup(self, token):
        invite = BlogWriterInvite.objects.filter(token=token).first()
        if invite is None or not invite.is_valid():
            return None, None

        user = get_user_model().objects.filter(
            email__iexact=invite.email
        ).first()
        if user is None:
            return None, None

        return invite, user

    def get(self, request, token):
        invite, user = self._lookup(token)
        if invite is None:
            return Response(
                {
                    "valid": False,
                    "detail": (
                        "This invitation link is invalid, expired, or has "
                        "already been used."
                    ),
                },
                status=status.HTTP_410_GONE,
            )

        return Response({"valid": True, "email": invite.email})

    def post(self, request, token):
        invite, user = self._lookup(token)
        if invite is None:
            return Response(
                {
                    "detail": (
                        "This invitation link is invalid, expired, or has "
                        "already been used."
                    )
                },
                status=status.HTTP_410_GONE,
            )

        password = str(request.data.get("password", ""))
        confirm = str(
            request.data.get("password_confirm")
            or request.data.get("confirm_password")
            or ""
        )

        if not password:
            return Response(
                {"detail": "Enter a password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if password != confirm:
            return Response(
                {"detail": "The two passwords do not match."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(password, user=user)
        except ValidationError as exc:
            return Response(
                {"detail": " ".join(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(password)
        user.save(update_fields=["password"])

        invite.used_at = timezone.now()
        invite.save(update_fields=["used_at"])

        return Response(
            {
                "detail": "Password set. You can log in with your email now.",
                "email": invite.email,
            }
        )
