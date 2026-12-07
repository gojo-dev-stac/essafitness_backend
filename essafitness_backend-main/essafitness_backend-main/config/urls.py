from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import FileResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [path("api/", include("api.urls"))]

# The separately deployed Vercel frontend currently requests API endpoints at
# the domain root (for example, /services/). Keep those requests working when
# this deployment has no bundled frontend; Docker deployments with a build
# continue to serve the SPA routes below.
if not (settings.FRONTEND_DIST_DIR / "index.html").is_file():
    urlpatterns.append(path("", include("api.urls")))

urlpatterns += [
    path("admin/", admin.site.urls),
    path("writers/", include("accounts.urls")),
]


def spa_index(request):
    """Serve the built React app for client-side routes like /dashboard."""
    index_file = settings.FRONTEND_DIST_DIR / "index.html"
    if not index_file.exists():
        return JsonResponse(
            {
                "detail": (
                    "Frontend build not found. Run `npm run build` in the "
                    "frontend folder or use the Vite dev server."
                )
            },
            status=503,
        )
    return FileResponse(index_file.open("rb"), content_type="text/html")


# Uploaded media (blog covers) unless S3 is handling storage.
if not settings.USE_S3:
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        )
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Everything that is not the API, Django admin, writer area or static files
# falls through to the React router.
urlpatterns += [
    re_path(
        r"^(?!api/|admin/|static/|media/|writers/).*$",
        spa_index,
        name="spa-index",
    )
]
