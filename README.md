# Elonchi

Manba: [Shohruh5679/Elonchi](https://github.com/Shohruh5679/Elonchi).

Elonchi — uy-joy, transport, elektronika, ish, xizmatlar va boshqa mahsulotlar uchun e'lonlar platformasi. 12 ta kategoriya, sotish/ijara/xizmat/ish/qidiruv turlari, UZS va USD narxlari mavjud. Uy-joyga maydon va xonalar, transportga marka, model, yil va yurgan masofa kiritiladi.

E'lonlar moderatsiya va egasining nashr ruxsatidan keyin ommaga ko'rinadi. Sotuvchi tanlagan telefon yoki Telegram kontakti ochiq; like, favorit va e'lon yaratish uchun login kerak. Platforma xaridor bilan sotuvchini bog'laydi, xarid to'lovi yoki yetkazib berishni amalga oshirmaydi.

Python 3.12, Django 5.2 LTS, PostgreSQL va productionda Redis ishlatiladi.

## Lokal ishga tushirish (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
$env:DEBUG = "True"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Lokal `.env.example` SQLite va `DEBUG=True` bilan ishlaydi. PostgreSQL uchun `USE_SQLITE=False` va `DATABASE_URL` yozing. `.env` server environment qiymatlarini almashtirmaydi.

Demo ma'lumotlar: `python manage.py seed_data`. Bu buyruq faqat `DEBUG=True` muhitida 16 ta `[Demo]` e'lon va `elonchi_demo / Local-demo-only-42!` test hisobini yaratadi. Takroriy ishga tushirish e'lonlarni ko'paytirmaydi. Admin hisobini alohida `createsuperuser` bilan yarating. Demo bazani productionga ko'chirmang.

## Mavjud bazani yangilash

Mavjud bazani yangilashdan oldin backup oling va `python manage.py migrate` bajaring. `advertisements.0004` avvalgi profil maydonlarini olib tashlaydi; `0005` avvalgi e'lonlarni arxivlaydi, eski kategoriyalarni o'chirib qo'yadi va yangi 12 ta kategoriyani yaratadi. Arxiv ommaviy katalog, qidiruv, rasmlar, shaxsiy e'lonlar va saqlanganlar ro'yxatida ko'rinmaydi; administrator ma'lumotlarni ko'ra oladi. Eski yozuvlarni avtomatik qayta nashr qilish amalga oshirilmaydi. Olib tashlangan maydonlarni tiklash uchun oldingi backup kerak.

`accounts.0007` barcha mavjud public IDlarni `ELONCHI000012` ko'rinishiga yangilaydi. Login, parol, foydalanuvchi bazadagi IDsi va e'lonlar o'zgarmaydi. Oldin qo'llangan migratsiyalar qaytadan bajarilmaydi; ularni `--fake` bilan bekor qilmang.

Django sozlamalari `elonchi.settings`, WSGI ilovasi `elonchi.wsgi:application`, ASGI ilovasi `elonchi.asgi:application`. Hostingda qo'lda kiritilgan start command yoki `DJANGO_SETTINGS_MODULE` bo'lsa, shu nomlarga yangilang. Procfile va Railway konfiguratsiyasi yangi nom bilan tayyor.

## Tekshiruvlar

```powershell
python manage.py test --noinput
python manage.py makemigrations --check --dry-run
pip check
pip install pip-audit
python -m pip_audit -r requirements.txt
```

Testlar odatda alohida SQLite bazada ishlaydi. PostgreSQL uchun `DATABASE_URL` va `USE_SQLITE_FOR_TESTS=False` bering. GitHub Actions PostgreSQL va Redis bilan shu tekshiruvlarni bajarish uchun sozlangan.

UI grafit va yashil ranglarda, CSS 3D animatsiyalar bilan ishlaydi. Telefonlarda pastki navigatsiya, moslashuvchan kartochkalar va bosqichli e'lon formasi mavjud. `prefers-reduced-motion` sozlamasi hurmat qilinadi; JavaScript o'chirilsa e'lon formasi barcha bosqichlarini ko'rsatadi. Ikonkalar va animatsiyalar lokal fayllardan yuklanadi.

## Telegram va premium

`BOT_TOKEN`, alohida tasodifiy `BOT_API_SECRET` (kamida 32 belgi), `TELEGRAM_BOT_USERNAME` va `SITE_URL` sozlang. `python telegram_bot.py` alohida workerda ishlaydi; bot va web uchun `BOT_API_SECRET` bir xil bo'lsin. Django `SECRET_KEY` botga kerak emas. Bot API kaliti bo'sh bo'lsa endpointlar yopiq.

`/telegram/verify/` sahifasidagi token 20 daqiqa amal qiladi va bir marta ishlatiladi. `/start TOKEN` hisobni tasdiqlaydi. Telegram nomi profilda o'zgarsa, qayta tasdiqlash talab qilinadi.

Premium to'lovlarni tegishli huquqi bor administrator yaratadi. `/pay ORDERCODE` faqat tekshiruvga yuboradi; bank tranzaksiyasini tasdiqlamaydi. Admin to'lovni tekshirib aktivlashtiradi. Takroriy aktivlashtirish muddatni o'zgartirmaydi; yangi to'lov mavjud premium muddatiga qo'shiladi.

Production deploy, HTTPS, doimiy media, SMTP, backup va rollback: [DEPLOYMENT.md](DEPLOYMENT.md).

Oxirgi tekshiruv natijalari va live muhitda qolgan ishlar: [VALIDATION.md](VALIDATION.md).
