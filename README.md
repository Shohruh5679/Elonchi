# Dark Marketplace

Django + PostgreSQL asosida yozilgan xizmat e'lonlari platformasi. Interfeys qora rangda, mobilga mos, bosh sahifa vertikal scroll-snap feed bilan ishlaydi. Login qilmagan foydalanuvchiga anketa yaratish, like, favorit va kontakt ma'lumotlari cheklanadi.

## Texnologiyalar

- Python 3.11+
- Django
- Django REST Framework
- PostgreSQL
- Pillow
- django-filter
- django-cors-headers
- django-ratelimit
- Aiogram 3
- Gunicorn
- WhiteNoise

## PostgreSQL sozlash

PostgreSQL ichida database yarating:

```sql
CREATE DATABASE dark_marketplace;
CREATE USER dark_user WITH PASSWORD 'dark_password';
GRANT ALL PRIVILEGES ON DATABASE dark_marketplace TO dark_user;
```

`.env.example` faylidan `.env` yarating va qiymatlarni to'ldiring:

```env
SECRET_KEY=your-secret-key
DEBUG=True
DATABASE_URL=postgres://dark_user:dark_password@127.0.0.1:5432/dark_marketplace
ALLOWED_HOSTS=127.0.0.1,localhost
BOT_TOKEN=your-telegram-bot-token
SITE_URL=http://127.0.0.1:8000
USE_SQLITE=False
```

PostgreSQL ulanish xatosi chiqsa, `.env` ichidagi `DATABASE_URL` parol va database nomi sizdagi PostgreSQL bilan bir xil emas. Tez demo uchun vaqtincha `USE_SQLITE=True` qo'yib quyidagilarni ishlatish mumkin:

```bash
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

PostgreSQL rejimida esa `USE_SQLITE=False` bo'lishi va `DATABASE_URL` real login/parolga mos bo'lishi kerak.

## Windows ishga tushirish

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data
python manage.py runserver
```

## Linux/macOS ishga tushirish

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data
python manage.py runserver
```

## Telegram bot

`.env` ichida `BOT_TOKEN`, `SITE_URL` va `SECRET_KEY` to'g'ri bo'lishi kerak.
Premium uchun `PAYMENT_TELEGRAM_USERNAME` qiymatiga bot username yozilsa, premium order sahifasida Telegram tugmasi chiqadi.

```bash
python telegram_bot.py
```

Saytdagi `Telegram tasdiqlash` sahifasi token beradi. Botga quyidagi formatda yuboriladi:

```bash
/start TOKEN
```

Premium to'lov orderi uchun:

```bash
/pay ORDERCODE
```

Yoki order sahifasidagi Telegram tugmasi orqali `/start pay_ORDERCODE` yuboriladi. Bot orderni `Admin tekshiruvida` holatiga o'tkazadi. Admin panelda `Premium orders` ichidan orderni tanlab `Tanlangan buyurtmalarni aktiv qilish` actionini bossa, anketa premium bo'ladi.

## Test ma'lumotlari

```bash
python manage.py seed_data
```

Yaratiladigan admin:

```text
username: admin
password: admin123321
```

## Premium tariflar

Default tariflar migratsiya orqali yaratiladi:

```text
1 kunlik reklama  - 100 000 so'm
3 kunlik reklama  - 300 000 so'm
7 kunlik reklama  - 700 000 so'm
15 kunlik reklama - 1 500 000 so'm
30 kunlik reklama - 3 000 000 so'm
```

Admin panelda `/admin/payments/premiumpackage/` sahifasidan tarif nomi, kun soni, narxi va aktivligini o'zgartirish mumkin. `/premium/` sahifasida admin uchun tarif va buyurtmalar linki chiqadi.

## Testlar

```bash
python manage.py test
```

Test paytida, agar `DATABASE_URL` berilmagan bo'lsa, loyiha SQLite test fallback ishlatadi. Oddiy ishga tushirish PostgreSQL `DATABASE_URL` orqali ishlaydi.

## Muhim sahifalar

- `/` - bosh sahifa feed
- `/search/` - qidiruv va filtr
- `/accounts/register/` - ro'yxatdan o'tish
- `/accounts/login/` - login
- `/accounts/profile/` - profil
- `/ads/new/` - yangi anketa
- `/ads/mine/` - mening anketalarim
- `/ads/favorites/` - favoritlar
- `/premium/` - premium paketlar
- `/telegram/verify/` - Telegram tasdiqlash
- `/admin/` - admin panel

## Production eslatmalar

`.env` ichida `DEBUG=False`, kuchli `SECRET_KEY`, real `ALLOWED_HOSTS`, HTTPS va secure cookie sozlamalarini ishlating. Fayllar `media/`, statik fayllar esa `staticfiles/` orqali deploy qilinadi.
`SERVE_MEDIA_FILES=True` qiymati yuklangan rasmlarni Django orqali ko'rsatadi. Katta trafikda media fayllar uchun Nginx/CDN yoki S3-compatible storage ishlatish yaxshiroq.

## Railway deploy

Loyiha Railway + PostgreSQL uchun tayyorlangan:

- `Procfile` migrate, collectstatic va gunicorn start commandni bajaradi.
- `runtime.txt` Python 3.11 ni ko'rsatadi.
- `WhiteNoise` production static fayllarni serve qiladi.
- `DATABASE_URL` bo'lmasa, Railway PostgreSQL `PGHOST`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`, `PGPORT` env'lari avtomatik ishlatiladi.

Railway Variables bo'limida kamida quyidagilarni yozing:

```env
SECRET_KEY=strong-random-secret
DEBUG=False
ALLOWED_HOSTS=your-domain.uz,your-app.up.railway.app
CSRF_TRUSTED_ORIGINS=https://your-domain.uz,https://your-app.up.railway.app
SITE_URL=https://your-domain.uz
SERVE_MEDIA_FILES=True
USE_SQLITE=False
ADMIN_TELEGRAM_USERNAME=your_admin_username
BOT_TOKEN=your_bot_token
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_PASSWORD=strong-admin-password
DJANGO_SUPERUSER_EMAIL=admin@example.com
```

Railway PostgreSQL service qo'shsangiz, `PGHOST`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`, `PGPORT` qiymatlarini app service variables ichida Postgres service'dan reference qiling. Railway public domain chiqsa, `RAILWAY_PUBLIC_DOMAIN` ham avtomatik qo'shiladi.

Domain ulaganda:

```env
ALLOWED_HOSTS=your-domain.uz,www.your-domain.uz,your-app.up.railway.app
CSRF_TRUSTED_ORIGINS=https://your-domain.uz,https://www.your-domain.uz,https://your-app.up.railway.app
SITE_URL=https://your-domain.uz
```

Eslatma: Railway filesystem doimiy emas. User yuklagan rasmlar yo'qolmasligi uchun productionda Railway Volume (`MEDIA_ROOT=/data/media`) yoki S3-compatible storage ishlating. Volume ulanmasa, deploy/restartdan keyin eski rasmlar fayli yo'qolishi mumkin.
