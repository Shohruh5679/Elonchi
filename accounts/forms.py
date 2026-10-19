from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db.models import Q
from django.db import transaction
from core.images import validate_image

from .models import Profile
from .validators import validate_uz_phone


User = get_user_model()


class UserRegistrationForm(UserCreationForm):
    phone = forms.CharField(
        label="Telefon raqam", max_length=13, validators=[validate_uz_phone],
        widget=forms.TextInput(attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+998901234567"}),
    )
    telegram = forms.CharField(label="Telegram username", max_length=64, required=False)
    terms = forms.BooleanField(label="Foydalanish shartlariga roziman")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "phone",
            "telegram",
            "password1",
            "password2",
            "terms",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Foydalanuvchi nomi"
        self.fields["username"].widget.attrs.pop("autofocus", None)
        self.fields["username"].widget.attrs.update({"autocomplete": "username", "autocapitalize": "none"})

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(email__iexact=username).exclude(email="").exists() or Profile.objects.filter(phone=username).exists():
            raise forms.ValidationError("Bu username boshqa foydalanuvchining login ma'lumotiga mos keladi.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Bu username band.")
        return username

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not phone:
            return None
        if Profile.objects.filter(phone=phone).exists():
            raise forms.ValidationError("Bu telefon raqam band.")
        return phone

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            profile = user.profile
            profile.phone = self.cleaned_data["phone"]
            profile.telegram = self.cleaned_data["telegram"]
            profile.save(update_fields=["phone", "telegram", "updated_at"])
        return user


class IdentifierAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Foydalanuvchi nomi, telefon yoki email",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
    )
    remember_me = forms.BooleanField(required=False, label="Meni eslab qol")

    def clean(self):
        identifier = self.cleaned_data.get("username", "").strip()
        password = self.cleaned_data.get("password")

        if identifier and password:
            user_obj = (
                User.objects.filter(
                    Q(username__iexact=identifier)
                    | Q(email__iexact=identifier)
                    | Q(profile__phone=identifier)
                )
                .select_related("profile")
                .first()
            )
            auth_username = user_obj.username if user_obj else identifier
            self.user_cache = authenticate(
                self.request,
                username=auth_username,
                password=password,
            )
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(label="Ism", max_length=150, widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(label="Familiya", max_length=150, widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    email = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    class Meta:
        model = Profile
        fields = ["avatar", "phone", "telegram", "first_name", "last_name", "email"]
        labels = {"avatar": "Profil rasmi", "phone": "Telefon raqam", "telegram": "Telegram username"}
        widgets = {"phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email
        self.fields["phone"].required = True

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        qs = Profile.objects.filter(phone=phone).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Bu telefon raqam band.")
        return phone

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            validate_image(avatar)
        return avatar

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.user_id)
        if qs.exists() or User.objects.filter(username__iexact=email).exclude(pk=self.instance.user_id).exists():
            raise forms.ValidationError("Bu email band.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if "telegram" in self.changed_data:
            profile.telegram_verified = False
            profile.telegram_user_id = None
        if commit:
            user.save(update_fields=["first_name", "last_name", "email"])
            profile.save()
        return profile
