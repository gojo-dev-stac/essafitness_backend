from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import BlogWriterInvite

from .models import BlogPost, Booking, Service

User = get_user_model()


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "description", "optional_questions"]


class BookingCreateSerializer(serializers.ModelSerializer):
    service = serializers.PrimaryKeyRelatedField(queryset=Service.objects.all())
    email = serializers.EmailField(write_only=True, required=False, allow_blank=True)
    name = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        max_length=150,
    )
    answers = serializers.JSONField(required=False)

    class Meta:
        model = Booking
        fields = ["id", "service", "answers", "email", "name", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]

    def validate_answers(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("answers must be a JSON object.")
        return value

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user

        email = str(attrs.pop("email", "") or "").strip()
        name = str(attrs.pop("name", "") or "").strip()

        # Authenticated users can rely on their account email if none is sent.
        if not email and user.is_authenticated:
            email = user.email
        if not email:
            raise serializers.ValidationError(
                {"email": "Email is required so we can send the confirmation."}
            )

        # Keep contact details with the answers so the booking is self-contained.
        answers = attrs.get("answers") or {}
        answers.setdefault("email", email)
        if name:
            answers.setdefault("name", name)
        attrs["answers"] = answers

        self._booking_email = email
        if name:
            self._booking_name = name
        elif user.is_authenticated:
            self._booking_name = user.get_full_name()
        else:
            self._booking_name = ""

        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user if request.user.is_authenticated else None
        return Booking.objects.create(user=user, **validated_data)

    @property
    def booking_email(self):
        return getattr(self, "_booking_email", "")

    @property
    def booking_name(self):
        return getattr(self, "_booking_name", "")


class BookingMeSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "service",
            "service_name",
            "answers",
            "status",
            "created_at",
        ]


class AdminBookingSerializer(serializers.ModelSerializer):
    """Booking payload for the staff-only dashboard."""

    service_name = serializers.CharField(source="service.name", read_only=True)
    contact_email = serializers.SerializerMethodField()
    customer_name = serializers.SerializerMethodField()
    is_guest = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "service",
            "service_name",
            "answers",
            "status",
            "created_at",
            "contact_email",
            "customer_name",
            "is_guest",
            "user_email",
        ]

    def get_contact_email(self, obj):
        return str(obj.answers.get("email") or (obj.user.email if obj.user else ""))

    def get_customer_name(self, obj):
        name = str(obj.answers.get("name") or "").strip()
        if not name and obj.user:
            name = obj.user.get_full_name()
        return name

    def get_is_guest(self, obj):
        return obj.user_id is None

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None


class BlogPostListSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField()

    class Meta:
        model = BlogPost
        fields = [
            "id",
            "title",
            "cover_image",
            "seo_title",
            "seo_description",
            "seo_tags",
            "author",
            "created_at",
        ]


class BlogPostDetailSerializer(BlogPostListSerializer):
    class Meta(BlogPostListSerializer.Meta):
        fields = BlogPostListSerializer.Meta.fields + ["content"]


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "is_staff",
            "is_superuser",
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "password"]

    def validate_email(self, value):
        email = User.objects.normalize_email(value.strip()).lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this email exists.")
        return email

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class BlogPostAdminSerializer(serializers.ModelSerializer):
    """Full blog post payload for the custom admin/writer dashboard."""

    author_email = serializers.CharField(source="author.email", read_only=True)
    cover_image_url = serializers.SerializerMethodField()

    class Meta:
        model = BlogPost
        fields = [
            "id",
            "title",
            "content",
            "cover_image",
            "cover_image_url",
            "seo_title",
            "seo_description",
            "seo_tags",
            "status",
            "author_email",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "author_email"]

    def get_cover_image_url(self, obj):
        if not obj.cover_image:
            return ""
        url = obj.cover_image.url
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def validate_content(self, value):
        if not str(value or "").strip():
            raise serializers.ValidationError(
                "Write some content before saving the post."
            )
        return value

    def validate_seo_title(self, value):
        return str(value or "").strip()

    def validate_seo_description(self, value):
        return str(value or "").strip()

    def validate_seo_tags(self, value):
        return str(value or "").strip()


class AdminUserSerializer(serializers.ModelSerializer):
    """User row for the admin user-management table."""

    is_blocked = serializers.SerializerMethodField()
    post_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "is_staff",
            "is_superuser",
            "is_active",
            "is_blocked",
            "date_joined",
            "last_login",
            "post_count",
        ]

    def get_is_blocked(self, obj):
        return not obj.is_active

    def get_post_count(self, obj):
        return obj.blog_posts.count()


class BlogWriterInviteSerializer(serializers.ModelSerializer):
    """Invitation row for the writers panel."""

    invited_by_email = serializers.CharField(
        source="invited_by.email", read_only=True
    )
    status = serializers.SerializerMethodField()
    invite_link = serializers.SerializerMethodField()

    class Meta:
        model = BlogWriterInvite
        fields = [
            "id",
            "email",
            "status",
            "invite_link",
            "created_at",
            "used_at",
            "invited_by_email",
        ]

    def get_status(self, obj):
        if obj.used_at:
            return "used"
        return "pending" if obj.is_valid() else "expired"

    def get_invite_link(self, obj):
        if obj.used_at:
            return ""
        from accounts.invites import build_invite_link

        return build_invite_link(obj)
