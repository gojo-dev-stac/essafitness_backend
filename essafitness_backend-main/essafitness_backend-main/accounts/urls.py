from django.urls import path

from .views import accept_blog_invite

urlpatterns = [
    path("accept/<uuid:token>/", accept_blog_invite, name="accept-blog-invite"),
]
