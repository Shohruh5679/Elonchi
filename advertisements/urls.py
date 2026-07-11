from django.urls import path

from .views import (
    AdvertisementCreateView,
    AdvertisementDeleteView,
    AdvertisementDetailView,
    AdvertisementSubmittedView,
    AdvertisementUpdateView,
    FavoriteAdvertisementsView,
    HomeView,
    MyAdvertisementsView,
    SearchView,
    delete_image,
    report_ad,
    serve_ad_image,
)

app_name = "advertisements"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("search/", SearchView.as_view(), name="search"),
    path("ads/new/", AdvertisementCreateView.as_view(), name="create"),
    path("ads/<int:pk>/submitted/", AdvertisementSubmittedView.as_view(), name="submitted"),
    path("ads/mine/", MyAdvertisementsView.as_view(), name="my_ads"),
    path("ads/favorites/", FavoriteAdvertisementsView.as_view(), name="favorites"),
    path("ads/<int:pk>/", AdvertisementDetailView.as_view(), name="detail"),
    path("ads/<int:pk>/edit/", AdvertisementUpdateView.as_view(), name="update"),
    path("ads/<int:pk>/delete/", AdvertisementDeleteView.as_view(), name="delete"),
    path("ads/<int:pk>/report/", report_ad, name="report"),
    path("images/<int:pk>/file/", serve_ad_image, name="image_file"),
    path("images/<int:pk>/delete/", delete_image, name="delete_image"),
]
