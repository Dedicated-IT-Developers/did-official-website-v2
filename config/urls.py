from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.urls.resolvers import URLPattern

from . import auth_views
from did_djcore.auth import urls as package_auth_urls


auth_urlpatterns = [
    URLPattern(route.pattern, auth_views.register_view, route.default_args, route.name)
    if route.name == "register"
    else URLPattern(route.pattern, auth_views.activation_resend_view, route.default_args, route.name)
    if route.name == "activation_resend"
    else URLPattern(route.pattern, auth_views.activate_view, route.default_args, route.name)
    if route.name == "activate"
    else URLPattern(
        route.pattern,
        auth_views.initial_password_setup_view,
        route.default_args,
        route.name,
    )
    if route.name == "initial_password_setup"
    else route
    for route in package_auth_urls.urlpatterns
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include((auth_urlpatterns, "core_auth"), namespace="core_auth")),
    path("member/", include("website.member_urls")),
    path("", include("website.urls")),
]

handler404 = "website.views.error_404"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
