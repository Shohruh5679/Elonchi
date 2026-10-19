from django import forms
from django.utils import timezone

from .models import Advertisement, AdvertisementImage, Report, validate_ad_image


class AdvertisementForm(forms.ModelForm):
    terms = forms.BooleanField(label="Foydalanish shartlariga roziman")

    class Meta:
        model = Advertisement
        fields = [
            "first_name",
            "last_name",
            "age",
            "birth_date",
            "gender",
            "height",
            "weight",
            "bust_size",
            "region",
            "city",
            "phone",
            "telegram",
            "title",
            "short_description",
            "description",
            "category",
            "hourly_price",
            "daily_price",
            "night_price",
            "negotiable",
            "terms",
        ]
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date"}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel", "placeholder": "+998901234567"}),
            "description": forms.Textarea(attrs={"rows": 5}),
            "short_description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "first_name": "Ism",
            "last_name": "Familiya",
            "age": "Yosh",
            "birth_date": "Tug'ilgan sana",
            "gender": "Jinsi",
            "height": "Bo'yi",
            "weight": "Vazni",
            "bust_size": "Ko'krak o'lchami",
            "region": "Viloyat",
            "city": "Shahar yoki tuman",
            "phone": "Telefon raqam",
            "telegram": "Telegram username",
            "title": "E'lon sarlavhasi",
            "short_description": "Qisqa tavsif",
            "description": "To'liq tavsif",
            "category": "Kategoriya",
            "hourly_price": "Xizmat narxi (so'm)",
            "daily_price": "1 soat narxi (so'm)",
            "night_price": "Tun narxi (so'm)",
            "negotiable": "Narx kelishiladi",
        }

    def clean(self):
        cleaned = super().clean()
        born = cleaned.get("birth_date")
        if born:
            today = timezone.localdate()
            age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
            if not 18 <= age <= 100:
                self.add_error("birth_date", "Yosh 18 va 100 oralig'ida bo'lishi kerak.")
            elif cleaned.get("age") and cleaned["age"] != age:
                self.add_error("age", "Yosh tug'ilgan sanaga mos kelmaydi.")
            else:
                cleaned["age"] = age
        if not cleaned.get("age") and not cleaned.get("birth_date"):
            self.add_error("age", "Yosh yoki tug'ilgan sanani kiriting.")
        if not (
            cleaned.get("hourly_price")
            or cleaned.get("daily_price")
            or cleaned.get("night_price")
            or cleaned.get("negotiable")
        ):
            self.add_error("hourly_price", "Narx kiriting yoki 'Narx kelishiladi'ni belgilang.")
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
