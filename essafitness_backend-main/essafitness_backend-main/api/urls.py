from django.urls import path

from .admin_views import (
    AdminBookingConfirmView,
    AdminBookingDetailView,
    AdminBookingListView,
    AdminPostDetailView,
    AdminPostListView,
    AdminSendEmailView,
    AdminUserBlockView,
    AdminUserDetailView,
    AdminUserListView,
    AdminWritersView,
)
from .views import (
    WriterInviteView,
    BlogPostDetailView,
    BlogPostListView,
    BookingCreateView,
    ContactMessageView,
    HealthView,
    HomeView,
    LoginView,
    MeView,
    MyBookingsView,
    RegisterView,
    ServiceListView,
)

urlpatterns = [
    path("", HomeView.as_view(), name="api-home"),
    path("health/", HealthView.as_view(), name="api-health"),
    path("contact/", ContactMessageView.as_view(), name="api-contact"),
    path("services/", ServiceListView.as_view(), name="api-services"),
    path("bookings/", BookingCreateView.as_view(), name="api-booking-create"),
    path("bookings/mine/", MyBookingsView.as_view(), name="api-my-bookings"),
    path("posts/", BlogPostListView.as_view(), name="api-post-list"),
    path("posts/<int:pk>/", BlogPostDetailView.as_view(), name="api-post-detail"),
    path("auth/register/", RegisterView.as_view(), name="api-register"),
    path("auth/login/", LoginView.as_view(), name="api-login"),
    path("auth/me/", MeView.as_view(), name="api-me"),
    path(
        "writers/invite/<uuid:token>/",
        WriterInviteView.as_view(),
        name="api-writer-invite",
    ),
    path(
        "admin/bookings/",
        AdminBookingListView.as_view(),
        name="api-admin-bookings",
    ),
    path(
        "admin/bookings/<int:pk>/confirm/",
        AdminBookingConfirmView.as_view(),
        name="api-admin-booking-confirm",
    ),
    path(
        "admin/bookings/<int:pk>/",
        AdminBookingDetailView.as_view(),
        name="api-admin-booking-detail",
    ),
    path("admin/send-email/", AdminSendEmailView.as_view(), name="api-admin-send-email"),
    path("admin/posts/", AdminPostListView.as_view(), name="api-admin-posts"),
    path(
        "admin/posts/<int:pk>/",
        AdminPostDetailView.as_view(),
        name="api-admin-post-detail",
    ),
    path("admin/writers/", AdminWritersView.as_view(), name="api-admin-writers"),
    path("admin/users/", AdminUserListView.as_view(), name="api-admin-users"),
    path(
        "admin/users/<int:pk>/",
        AdminUserDetailView.as_view(),
        name="api-admin-user-detail",
    ),
    path(
        "admin/users/<int:pk>/<str:action>/",
        AdminUserBlockView.as_view(),
        name="api-admin-user-block",
    ),
]
