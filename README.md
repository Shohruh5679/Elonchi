# UZQIZLAR

Django + PostgreSQL asosidagi e'lonlar platformasi. Anketalar moderatsiya va egasining nashr ruxsatidan keyin ommaga ko'rinadi. Kontaktlar tasdiqlangan anketalarda ochiq; like, favorit va anketa yaratish uchun login kerak.

Python 3.12, Django 5.2 LTS, PostgreSQL va productionda Redis ishlatiladi.

## Lokal ishga tushirish (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Lokal `.env.example` SQLite va `DEBUG=True` bilan ishlaydi. PostgreSQL uchun `USE_SQLITE=False` va `DATABASE_URL` yozing. `.env` server environment qiymatlarini almashtirmaydi.

Demo ma'lumotlar: `python manage.py seed_data`. Bu buyruq faqat `DEBUG=True` muhitida ishlaydi; yangi demo admin `admin / admin123321`, yangi demo userlar `user1..user10 / user12345`. Mavjud admin paroli o'zgartirilmaydi. Demo bazani productionga ko'chirmang.

## Tekshiruvlar

```powershell
python manage.py test --noinput
python manage.py makemigrations --check --dry-run
pip check
pip install pip-audit
python -m pip_audit -r requirements.txt
```

Testlar odatda alohida SQLite bazada ishlaydi. PostgreSQL uchun `DATABASE_URL` va `USE_SQLITE_FOR_TESTS=False` bering. GitHub Actions PostgreSQL va Redis bilan shu tekshiruvlarni bajarish uchun sozlangan.

UI grafit va yashil ranglarda, CSS 3D animatsiyalar bilan ishlaydi. Telefonlarda pastki navigatsiya, moslashuvchan kartochkalar va bosqichli anketa formasi mavjud. `prefers-reduced-motion` sozlamasi hurmat qilinadi; JavaScript o'chirilsa anketa formasi barcha bosqichlarini ko'rsatadi. Ikonkalar va animatsiyalar lokal fayllardan yuklanadi.

## Telegram va premium

`BOT_TOKEN`, alohida tasodifiy `BOT_API_SECRET` (kamida 32 belgi), `TELEGRAM_BOT_USERNAME` va `SITE_URL` sozlang. `python telegram_bot.py` alohida workerda ishlaydi; bot va web uchun `BOT_API_SECRET` bir xil bo'lsin. Django `SECRET_KEY` botga kerak emas. Bot API kaliti bo'sh bo'lsa endpointlar yopiq.

`/telegram/verify/` sahifasidagi token 20 daqiqa amal qiladi va bir marta ishlatiladi. `/start TOKEN` hisobni tasdiqlaydi. Telegram nomi profilda o'zgarsa, qayta tasdiqlash talab qilinadi.

Premium to'lovlarni tegishli huquqi bor administrator yaratadi. `/pay ORDERCODE` faqat tekshiruvga yuboradi; bank tranzaksiyasini tasdiqlamaydi. Admin to'lovni tekshirib aktivlashtiradi. Takroriy aktivlashtirish muddatni o'zgartirmaydi; yangi to'lov mavjud premium muddatiga qo'shiladi.

Production deploy, HTTPS, doimiy media, SMTP, backup va rollback: [DEPLOYMENT.md](DEPLOYMENT.md).

Oxirgi tekshiruv natijalari va live muhitda qolgan ishlar: [VALIDATION.md](VALIDATION.md).
