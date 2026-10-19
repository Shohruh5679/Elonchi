from django import forms
from django.core.exceptions import PermissionDenied
from django.contrib import admin, messages
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import Profile


class PublishPermissionGrantForm(forms.Form):
    identifier = forms.CharField(
        label="Foydalanuvchi ID",
        max_length=64,
        help_text="Masalan: UZQIZLAR000012, Django user ID yoki username.",
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    change_list_template = "admin/accounts/profile/change_list.html"
    list_display = (
        "public_id",
        "user_db_id",
        "user",
        "phone",
        "telegram",
        "telegram_verified",
        "permission_badge",
        "publish_permission_granted_at",
        "created_at",
    )
    list_filter = ("can_publish_ads", "telegram_verified", "created_at")
    search_fields = (
        "public_id",
        "user__username",
        "user__first_name",
        "user__last_name",
        "phone",
        "telegram",
        "user__email",
    )
    readonly_fields = (
        "public_id",
        "publish_permission_granted_at",
        "publish_permission_granted_by",
        "created_at",
        "updated_at",
    )
    actions = ("grant_publish_access", "revoke_publish_access")

    fieldsets = (
        (
            "Foydalanuvchi",
            {
                "fields": (
                    "user",
                    "public_id",
                    "avatar",
                    "phone",
                    "telegram",
                    "telegram_verified",
                )
            },
        ),
        (
            "Anketa ko'rinishi ruxsati",
            {
                "fields": (
                    "can_publish_ads",
                    "publish_permission_granted_at",
                    "publish_permission_granted_by",
                )
            },
        ),
        ("Sana", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(ordering="user__id", description="Django ID")
    def user_db_id(self, obj):
        return obj.user_id

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "grant-ad-access/",
                self.admin_site.admin_view(self.grant_ad_access_view),
                name="accounts_profile_grant_ad_access",
            )
        ]
        return custom_urls + urls

    def get_profile_by_identifier(self, identifier):
        identifier = identifier.strip()
        lookup = Q(public_id__iexact=identifier) | Q(user__username__iexact=identifier)
        if identifier.isdigit():
            lookup |= Q(user_id=int(identifier)) | Q(id=int(identifier))
        return Profile.objects.select_related("user").filter(lookup).first()

    def grant_ad_access_view(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        form = PublishPermissionGrantForm(request.POST or None)
        profile = None
        if request.method == "POST" and form.is_valid():
            profile = self.get_profile_by_identifier(form.cleaned_data["identifier"])
            if not profile:
                form.add_error("identifier", "Bu ID bo'yicha foydalanuvchi topilmadi.")
            else:
                action = request.POST.get("permission_action", "grant")
                if action == "revoke":
                    profile.revoke_ad_publish_permission()
                    self.message_user(
                        request,
                        f"{profile.public_id} uchun anketa ko'rinishi ruxsati olib tashlandi.",
                        messages.WARNING,
                    )
                else:
                    profile.grant_ad_publish_permission(request.user)
                    self.message_user(
                        request,
                        f"{profile.public_id} uchun anketa ko'rinishi ruxsati berildi.",
                        messages.SUCCESS,
                    )
                return redirect("admin:accounts_profile_changelist")

        context = {
            **self.admin_site.each_context(request),
            "title": "ID orqali anketa ruxsati berish",
            "opts": self.model._meta,
            "form": form,
            "profile": profile,
            "changelist_url": reverse("admin:accounts_profile_changelist"),
        }
        return render(request, "admin/accounts/profile/grant_ad_access.html", context)

    @admin.action(description="Tanlanganlarga anketa ko'rinishi ruxsatini berish")
    def grant_publish_access(self, request, queryset):
        updated = queryset.update(
            can_publish_ads=True,
            publish_permission_granted_at=timezone.now(),
            publish_permission_granted_by=request.user,
        )
        self.message_user(request, f"{updated} ta foydalanuvchiga ruxsat berildi.")

    @admin.action(description="Tanlanganlardan anketa ko'rinishi ruxsatini olish")
    def revoke_publish_access(self, request, queryset):
        updated = queryset.update(
            can_publish_ads=False,
            publish_permission_granted_at=None,
            publish_permission_granted_by=None,
        )
        self.message_user(request, f"{updated} ta foydalanuvchidan ruxsat olindi.")

    @admin.display(description="Ruxsat")
    def permission_badge(self, obj):
        if obj.can_publish_ads:
            return format_html('<span style="color:#16a34a;font-weight:700;">Berilgan</span>')
        return format_html('<span style="color:#dc2626;font-weight:700;">Yo\'q</span>')
