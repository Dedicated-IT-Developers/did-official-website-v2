from did_djcore.auth.backends import EmailBackend
from django.contrib.auth import get_user_model


class LegacyAwareEmailBackend(EmailBackend):
    """Keep legacy email verification on public login, without changing admin rules."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        admin_login = request is not None and request.path.startswith("/admin/")
        if admin_login and username and password is not None:
            user_model = get_user_model()
            try:
                legacy_user = user_model.objects.get(username__iexact=username.strip())
            except user_model.DoesNotExist:
                legacy_user = None
            if legacy_user is not None:
                if legacy_user.check_password(password) and self.user_can_authenticate(legacy_user):
                    return legacy_user
                return None

        user = super().authenticate(request, username=username, password=password, **kwargs)

        if user is None:
            return None

        if not getattr(user, "is_email_verified", True):
            # The old public login required email verification. Django admin
            # separately relies on is_active, is_staff, and model permissions.
            if request is None or not request.path.startswith("/admin/"):
                return None
        return user
