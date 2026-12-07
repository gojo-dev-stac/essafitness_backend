from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse

from .emails import send_blog_writer_invite
from .invites import build_invite_link, create_blog_writer_invite
from .models import BlogWriterInvite, User


class InviteWriterForm(forms.Form):
    email = forms.EmailField(
        label="Writer email",
        widget=forms.EmailInput(
            attrs={"class": "vTextField", "placeholder": "writer@example.com"}
        ),
    )


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    ordering = ("email",)
    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
        "date_joined",
    )
    list_filter = ("is_active", "is_staff", "is_superuser")
    search_fields = ("email", "first_name", "last_name")
    readonly_fields = ("last_login", "date_joined")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2", "is_staff"),
            },
        ),
    )
    actions = ("block_users", "unblock_users")

    @admin.action(description="Block selected users (revoke login)")
    def block_users(self, request, queryset):
        target = queryset.exclude(pk=request.user.pk)
        count = target.update(is_active=False)
        self.message_user(request, f"{count} user(s) blocked.", messages.SUCCESS)

    @admin.action(description="Unblock selected users")
    def unblock_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} user(s) unblocked.", messages.SUCCESS)


@admin.register(BlogWriterInvite)
class BlogWriterInviteAdmin(admin.ModelAdmin):
    list_display = ("email", "created_at", "used_at", "invited_by")
    list_filter = ("created_at", "used_at")
    search_fields = ("email",)
    readonly_fields = ("token", "created_at", "used_at")
    actions = ("resend_invite",)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "invite/",
                self.admin_site.admin_view(self.invite_view),
                name="accounts_blogwriterinvite_invite",
            )
        ]
        return custom + urls

    def invite_view(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied

        form = InviteWriterForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            email = form.cleaned_data["email"]
            invite = create_blog_writer_invite(email, invited_by=request.user)
            link = build_invite_link(invite)

            if send_blog_writer_invite(email, link):
                self.message_user(
                    request,
                    f"Invitation email sent to {email}.",
                    messages.SUCCESS,
                )
            else:
                self.message_user(
                    request,
                    f"Email could not be sent. Share this link manually: {link}",
                    messages.WARNING,
                )
            return redirect("admin:accounts_blogwriterinvite_changelist")

        context = {
            **self.admin_site.each_context(request),
            "title": "Invite blog writer",
            "form": form,
            "opts": self.model._meta,
        }
        return TemplateResponse(request, "admin/invite_writer.html", context)

    @admin.action(description="Resend invitation email")
    def resend_invite(self, request, queryset):
        sent = 0
        for invite in queryset:
            link = build_invite_link(invite)
            if send_blog_writer_invite(invite.email, link):
                sent += 1
        self.message_user(
            request,
            f"Invitation resent to {sent} writer(s).",
            messages.SUCCESS,
        )
