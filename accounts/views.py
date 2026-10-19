from django.contrib import messages
from django.db import IntegrityError
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, PasswordResetView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import DeleteView, DetailView, UpdateView
from django.views.generic.edit import FormView
from django_ratelimit.decorators import ratelimit

from interactions.models import Favorite, Like
from .forms import IdentifierAuthenticationForm, ProfileUpdateForm, UserRegistrationForm
from .models import Profile


@method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True), name="dispatch")
class RegisterView(SuccessMessageMixin, FormView):
    template_name = "accounts/register.html"
    form_class = UserRegistrationForm
    success_url = reverse_lazy("accounts:profile")
    success_message = "Ro'yxatdan o'tish muvaffaqiyatli yakunlandi."

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            user = form.save()
        except IntegrityError:
            form.add_error(None, "Username yoki telefon raqam band. Ma'lumotlarni tekshiring.")
            return self.form_invalid(form)
        login(self.request, user)
        return super().form_valid(form)


@method_decorator(
    ratelimit(key="ip", rate="5/m", method="POST", block=True),
    name="dispatch",
)
class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = IdentifierAuthenticationForm

    def get_success_url(self):
        if self.request.user.is_staff and not self.get_redirect_url():
            return reverse("admin:index")
        return super().get_success_url()

    def form_valid(self, form):
        response = super().form_valid(form)
        if not form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(0)
        messages.success(self.request, "Xush kelibsiz.")
        return response


class ProfileView(LoginRequiredMixin, DetailView):
    model = Profile
    template_name = "accounts/profile.html"
    context_object_name = "profile"

    def get_object(self, queryset=None):
        return self.request.user.profile

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["ads"] = user.advertisements.filter(category__is_active=True).select_related("category").prefetch_related(
            "images"
        )
        context["favorites"] = (
            Favorite.objects.filter(user=user)
            .filter(
                advertisement__status="approved",
                advertisement__owner__profile__can_publish_ads=True,
                advertisement__category__is_active=True,
            )
            .select_related("advertisement", "advertisement__category")
            .prefetch_related("advertisement__images")
        )
        context["liked_ads"] = (
            Like.objects.filter(user=user)
            .filter(
                advertisement__status="approved",
                advertisement__owner__profile__can_publish_ads=True,
                advertisement__category__is_active=True,
            )
            .select_related("advertisement", "advertisement__category")
            .prefetch_related("advertisement__images")
        )
        return context


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileUpdateForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")
    success_message = "Profil yangilandi."

    def get_object(self, queryset=None):
        return self.request.user.profile

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, "Telefon raqam band. Ma'lumotlarni tekshiring.")
            return self.form_invalid(form)


class ProfileDeleteView(LoginRequiredMixin, DeleteView):
    model = Profile
    template_name = "accounts/profile_delete.html"
    success_url = reverse_lazy("advertisements:home")

    def get_object(self, queryset=None):
        return self.request.user.profile

    def form_valid(self, form):
        user = self.request.user
        response = super().form_valid(form)
        user.delete()
        messages.success(self.request, "Profil o'chirildi.")
        return response


@method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True), name="dispatch")
class CustomPasswordResetView(PasswordResetView):
    pass
