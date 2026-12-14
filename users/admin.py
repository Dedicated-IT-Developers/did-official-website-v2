from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction

from did_djcore.auth.services import resend_activation, send_initial_password_setup

from .models import CustomUser


class MemberAccountAdminForm(forms.ModelForm):
    """Admin account form with no Django privilege or activation controls."""

    class Meta:
        model = CustomUser
        fields = ("username", "email", "first_name", "last_name", "role")


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    add_form = MemberAccountAdminForm
    actions = ("reissue_activation_invitations",)
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "email", "first_name", "last_name", "role")}),
    )

    def user_change_password(self, request, id, form_url=""):
        if not request.user.is_superuser:
            raise PermissionDenied
        return super().user_change_password(request, id, form_url)

    def get_form(self, request, obj=None, **kwargs):
        if obj is None or not request.user.is_superuser:
            kwargs["form"] = MemberAccountAdminForm
        return super().get_form(request, obj, **kwargs)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            queryset = queryset.filter(is_staff=False, is_superuser=False)
        return queryset

    def has_view_permission(self, request, obj=None):
        if obj and not request.user.is_superuser and (obj.is_staff or obj.is_superuser):
            return False
        return super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if obj and not request.user.is_superuser and (obj.is_staff or obj.is_superuser):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and not request.user.is_superuser and (obj.is_staff or obj.is_superuser):
            return False
        return super().has_delete_permission(request, obj)

    @admin.action(description="Reissue activation invitation")
    def reissue_activation_invitations(self, request, queryset):
        """Reissue package invitation mail without changing account privileges."""
        sent = 0
        pending_users = (
            queryset.filter(is_active=False, core_pending_activation__isnull=False)
            .select_related("core_pending_activation")
            .distinct()
        )
        for user in pending_users:
            if user.core_pending_activation.requires_password_setup:
                send_initial_password_setup(request=request, user=user)
                sent += 1
            elif resend_activation(request=request, email=user.email) is not None:
                # Keep invitations created before DID-DJCore 1.1.0 on their
                # activation-only flow; migration 0003 defaults them to False.
                sent += 1
        skipped = queryset.count() - sent
        if sent:
            self.message_user(
                request,
                f"Activation invitation reissued to {sent} account(s).",
                level=messages.SUCCESS,
            )
        if skipped:
            self.message_user(
                request,
                f"{skipped} selected account(s) were not awaiting activation or could not be sent.",
                level=messages.WARNING,
            )

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets
        if not request.user.is_superuser:
            return ((None, {"fields": ("username", "email", "first_name", "last_name", "role")}),)
        return super().get_fieldsets(request, obj)

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        if not change:
            obj.is_active = False
            obj.is_staff = False
            obj.is_superuser = False
            obj.set_unusable_password()
            super().save_model(request, obj, form, change)
            send_initial_password_setup(request=request, user=obj)
            return

        if not request.user.is_superuser:
            current = CustomUser.objects.get(pk=obj.pk)
            obj.is_active = current.is_active
            obj.is_staff = current.is_staff
            obj.is_superuser = current.is_superuser
        super().save_model(request, obj, form, change)
