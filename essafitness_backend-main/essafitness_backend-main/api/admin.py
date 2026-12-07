from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.template.response import TemplateResponse
from django.urls import path

from .emails import send_booking_confirmation
from .models import BlogPost, Booking, Service

admin.site.site_header = "Essa Fitness Admin"
admin.site.site_title = "Essa Fitness Admin"
admin.site.index_title = "Manage coaching, bookings and content"


class BookingContactMixin:
    @admin.display(description="Contact email")
    def contact_email(self, obj):
        return obj.answers.get("email") or (obj.user.email if obj.user else "—")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "booking_count")
    search_fields = ("name", "description")

    @admin.display(description="Bookings")
    def booking_count(self, obj):
        return obj.bookings.count()


@admin.register(Booking)
class BookingAdmin(BookingContactMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "service",
        "contact_email",
        "user",
        "status",
        "created_at",
    )
    list_filter = ("service", "status", "created_at")
    search_fields = ("answers", "user__email")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    actions = ("send_confirmation_email",)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "grouped/",
                self.admin_site.admin_view(self.grouped_view),
                name="api_booking_grouped",
            )
        ]
        return custom + urls

    def grouped_view(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied

        services = Service.objects.prefetch_related(
            Prefetch(
                "bookings",
                queryset=Booking.objects.select_related("user").order_by(
                    "-created_at"
                ),
            )
        ).order_by("name")

        context = {
            **self.admin_site.each_context(request),
            "title": "Bookings grouped by service",
            "services": services,
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/bookings_grouped.html", context)

    @admin.action(description="Send confirmation email to selected bookings")
    def send_confirmation_email(self, request, queryset):
        sent = 0
        skipped = 0

        for booking in queryset.select_related("service", "user"):
            email = str(
                booking.answers.get("email")
                or (booking.user.email if booking.user else "")
            ).strip()
            name = str(booking.answers.get("name", "")).strip()

            if not email:
                skipped += 1
                continue

            if send_booking_confirmation(booking, email, name):
                sent += 1
            else:
                skipped += 1

        if sent:
            self.message_user(
                request,
                f"Confirmation email sent for {sent} booking(s).",
                messages.SUCCESS,
            )
        if skipped:
            self.message_user(
                request,
                f"{skipped} booking(s) skipped (no email or send failed).",
                messages.WARNING,
            )


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "status", "created_at")
    list_filter = ("status", "author", "created_at")
    search_fields = ("title", "content", "seo_tags")

    def get_readonly_fields(self, request, obj=None):
        fields = ["created_at"]
        # Writers can only own their posts; admins can reassign authors.
        if not request.user.is_superuser:
            fields.append("author")
        return fields

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            obj.author = request.user
        super().save_model(request, obj, form, change)
    fieldsets = (
        (None, {"fields": ("title", "content", "cover_image", "author", "status")}),
        (
            "SEO",
            {
                "fields": ("seo_title", "seo_description", "seo_tags"),
                "description": "Optional metadata used by search engines.",
            },
        ),
        ("Meta", {"fields": ("created_at",)}),
    )
