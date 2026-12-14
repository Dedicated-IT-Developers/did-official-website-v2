from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core import signing
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_http_methods

from did_djcore.auth.audit import audit
from did_djcore.auth.config import core_config
from did_djcore.auth.forms import ActivationResendForm
from did_djcore.auth.rate_limit import email_key, ip_key, rate_limit
from did_djcore.auth.services import activate_user, resend_activation, send_activation_email
from did_djcore.auth.tokens import SALT, make_activation_token
from did_djcore.auth.views import (
    initial_password_setup_view as package_initial_password_setup_view,
    register_view as package_register_view,
)
from did_djcore.models import PendingActivation


def register_view(request):
    if not settings.PUBLIC_REGISTRATION_ENABLED:
        return render(
            request,
            "core_auth/feature_unavailable.html",
            {"feature_name": "Public registration", "feature_message": "Account creation is currently managed by an administrator."},
            status=403,
        )
    return package_register_view(request)


@rate_limit(ip_key, lambda request: core_config("CORE.AUTH_ACTIVATION_RESEND_RATE", "3/h"), methods=["POST"])
@rate_limit(email_key("email"), lambda request: core_config("CORE.AUTH_ACTIVATION_RESEND_RATE", "3/h"), methods=["POST"])
@require_http_methods(["GET", "POST"])
def activation_resend_view(request):
    if not settings.PUBLIC_ACTIVATION_RESEND_ENABLED:
        return render(
            request,
            "core_auth/feature_unavailable.html",
            {"feature_name": "Activation resend", "feature_message": "Contact an administrator if you need a new activation email."},
            status=403,
        )
    form = ActivationResendForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        user_model = get_user_model()
        try:
            user = user_model.objects.get(email__iexact=email)
        except user_model.DoesNotExist:
            user = None

        if user is not None and user.is_active and not getattr(user, "is_email_verified", True):
            uid, token = make_activation_token(user)
            try:
                send_activation_email(request, user, uid, token)
            except Exception as exc:
                audit("legacy_verification_resend_delivery_failure", request, user, level="error", extra={"exception_class": exc.__class__.__name__})
            else:
                audit("legacy_verification_resend_requested", request, user)
        else:
            resend_activation(request=request, email=email)

        messages.success(
            request,
            "If this email belongs to an account awaiting verification, an activation email will be sent.",
        )
        return redirect("core_auth:activation_resend")
    return render(request, "core_auth/activation_resend.html", {"form": form})


def _resolve_active_legacy_verification(uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        payload = signing.loads(
            token,
            salt=SALT,
            max_age=int(core_config("CORE.AUTH_VERIFY_HOURS", 24) * 3600),
        )
    except (ValueError, TypeError, signing.BadSignature):
        return None

    if payload.get("purpose") != "activate" or str(payload.get("uid")) != uid:
        return None
    try:
        return get_user_model().objects.get(pk=uid, is_active=True, is_email_verified=False)
    except get_user_model().DoesNotExist:
        return None


def activate_view(request, uidb64, token):
    user = activate_user(request=request, uidb64=uidb64, token=token)
    if user is None:
        user = _resolve_active_legacy_verification(uidb64, token)

    if user is None:
        messages.error(request, "This activation link is invalid or expired.")
    else:
        if hasattr(user, "is_email_verified") and not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])
        audit("email_verification_completed", request, user)
        messages.success(request, "Your account is active and your email is verified. You may now sign in.")
    return redirect(reverse("core_auth:login"))


def initial_password_setup_view(request, uidb64, token):
    """Add the website's legacy email-verification state after package success."""
    response = package_initial_password_setup_view(request, uidb64, token)
    if (
        request.method != "POST"
        or response.status_code != 302
        or response.get("Location") != reverse("core_auth:login")
    ):
        return response

    # The package view validates and consumes the signed, single-use invitation
    # before redirecting here. Resolve the account only after that transaction
    # so this adapter does not create a stale pre-lock database snapshot.
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = get_user_model().objects.get(pk=uid, is_active=True)
    except (ValueError, TypeError, get_user_model().DoesNotExist):
        return response

    if (
        hasattr(user, "is_email_verified")
        and not user.is_email_verified
        and user.has_usable_password()
        and not PendingActivation.objects.filter(user_id=user.pk).exists()
    ):
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])
        audit("email_verification_completed", request, user)
    return response
