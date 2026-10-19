from django import forms
from .models import Advertisement, AdvertisementImage, Category, Report, validate_ad_image


class AdvertisementForm(forms.ModelForm):
    terms = forms.BooleanField(label="Foydalanish shartlariga roziman")
    description = forms.CharField(label="Batafsil tavsif", max_length=8000, widget=forms.Textarea(attrs={"rows": 5}))

    class Meta:
        model = Advertisement
        fields = ["title", "category", "listing_type", "short_description", "description",
                  "condition", "price", "currency", "price_unit", "negotiable",
                  "property_area", "rooms", "vehicle_make", "vehicle_model", "vehicle_year", "mileage",
                  "contact_name", "region", "city", "phone", "telegram", "contact_method", "terms"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Masalan, 2 xonali kvartira yoki Chevrolet Cobalt"}),
            "contact_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+998901234567"}),
            "description": forms.Textarea(attrs={"rows": 5}),
            "short_description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "contact_name": "Sotuvchi yoki tashkilot nomi",
            "region": "Viloyat",
            "city": "Shahar yoki tuman",
            "phone": "Telefon raqam",
            "telegram": "Telegram username",
            "title": "E'lon sarlavhasi",
            "short_description": "Qisqa tavsif",
            "description": "To'liq tavsif",
            "category": "Kategoriya",
            "listing_type": "E'lon turi", "price": "Narx", "currency": "Valyuta",
            "price_unit": "Narx davri", "condition": "Holati",
            "property_area": "Maydon (m²)", "rooms": "Xonalar soni",
            "vehicle_make": "Avtomobil markasi", "vehicle_model": "Modeli",
            "vehicle_year": "Ishlab chiqarilgan yili", "mileage": "Yurgan masofa (km)",
            "contact_method": "Bog'lanish usuli",
            "negotiable": "Narx kelishiladi",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)
        self.fields["contact_name"].required = True
        for name in ("price", "property_area"):
            self.fields[name].widget.attrs["inputmode"] = "decimal"

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        if category:
            if category.kind != Category.Kind.PROPERTY:
                cleaned.update(property_area=None, rooms=None)
            if category.kind != Category.Kind.VEHICLE:
                cleaned.update(vehicle_make="", vehicle_model="", vehicle_year=None, mileage=None)
            if category.kind in {Category.Kind.JOB, Category.Kind.SERVICE}:
                cleaned["condition"] = ""
        return cleaned


class ReportForm(forms.ModelForm):
    comment = forms.CharField(label="Izoh", required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 4}))
    class Meta:
        model = Report
        fields = ["reason", "comment"]
        labels = {"reason": "Shikoyat sababi"}
        widgets = {
            "comment": forms.Textarea(attrs={"rows": 4, "placeholder": "Izoh"}),
        }


class AdvertisementImageForm(forms.ModelForm):
    class Meta:
        model = AdvertisementImage
        fields = ["image", "is_main", "order"]

    def clean_image(self):
        image = self.cleaned_data["image"]
        validate_ad_image(image)
        return image
