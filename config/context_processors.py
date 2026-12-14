from django.conf import settings


def auth_feature_flags(request):
    return {
        "public_registration_enabled": settings.PUBLIC_REGISTRATION_ENABLED,
        "public_activation_resend_enabled": settings.PUBLIC_ACTIVATION_RESEND_ENABLED,
    }
