from django.urls import path

from .views import toggle_favorite, toggle_like

app_name = "interactions"

urlpatterns = [
    path("ads/<int:pk>/like/", toggle_like, name="toggle_like"),
    path("ads/<int:pk>/favorite/", toggle_favorite, name="toggle_favorite"),
]
