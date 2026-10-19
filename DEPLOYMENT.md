# Production deploy

## Konfiguratsiya

`.env.production.example` dagi qiymatlarni hosting secrets/variables bo'limiga kiriting. `SECRET_KEY` uchun kamida 50 belgili tasodifiy qiymat, bot integratsiyasi uchun undan farqli `BOT_API_SECRET` yarating:

```sh
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Har bir kalit uchun buyruqni alohida ishlating. Kalitlarni Git yoki logga yozmang. Eski kodda bot Django kalitidan foydalangan: avval ishlatilgan production `SECRET_KEY` ni almashtiring; mavjud sessiyalar qayta login talab qiladi.

`DEBUG=False`, `USE_SQLITE=False`, haqiqiy `ALLOWED_HOSTS`, HTTPS `SITE_URL`, PostgreSQL `DATABASE_URL` va `REDIS_URL` majburiy. Redis barcha web workerlar uchun bir xil bo'lishi kerak. Redis ishlamasa cheklangan endpointlar so'rovni o'tkazmaydi; `/ready/` 503 qaytaradi. Redis va PostgreSQL portlarini internetga ochmang. Tashqi DB/cache ulanishida provider talabiga mos TLS ishlating (`DB_SSL_REQUIRE=True`, `rediss://...`). `CORS_ALLOWED_ORIGINS` faqat alohida frontend zarur bo'lsa aniq originlar bilan to'ldiriladi.

`TRUST_PROXY_HEADERS=True` faqat kiruvchi `X-Forwarded-Proto` ni o'chirib, o'zi qayta yozadigan ishonchli ingress ortida ishlatiladi. Backend portini ingressdan tashqari tarmoqqa ochmang. Hosting Gunicorn uchun `FORWARDED_ALLOW_IPS` talab qilsa faqat ishonchli proxy IP/CIDR larini bering. Rate limit `REMOTE_ADDR` ga tayanadi. Proxy barcha foydalanuvchilarni bitta IP bilan ko'rsatsa, ingressda ishonchli real IP sozlang; mijoz yuborgan `X-Forwarded-For` bevosita ishonilmaydi.

## Railway

Railway CLI va [rasmiy hujjat](https://docs.railway.com/infrastructure-as-code) 2026-10-19 kuni tekshirildi: `railway.toml` eskirgan konfiguratsiya formati va mavjud legacy servicelarda faqat 2026-12-01 gacha o'qiladi. Yangi service yoki shu sanadan keyingi deployda quyidagi start/pre-deploy/healthcheck sozlamalarini Railway IaC orqali boshqaring. Bu repozitoriyda IaCga o'tish hali bajarilmagan; deploydan oldin `railway config migrate --show --variables unmanaged --service web` bilan rejasini ko'ring, keyin lokal faylni yaratib, `cutover` va `config plan` natijalarini tekshiring. Mavjud database/volume'ni o'chiradigan o'zgarishlarni qo'llamang. IaC fayli deploy paytida avtomatik o'qilmaydi, sozlamalar CLI orqali alohida qo'llanadi.

1. PostgreSQL va Redis service yarating, URL qiymatlarini web servicega reference qiling.
2. `.env.production.example` bo'yicha variables kiriting. `ALLOWED_HOSTS` ichiga haqiqiy domen, Railway domeni va `healthcheck.railway.app` ni qo'shing.
3. Doimiy volume ulab `MEDIA_ROOT=/data/media` qiling; app foydalanuvchisiga yozish ruxsati bering. Bir nechta replica uchun umumiy doimiy storage kerak; mahalliy volume bilan bitta replica ishlating.
4. `railway.toml` pre-deploy bosqichida migratsiyani, startda collectstatic va Gunicornni bajaradi. `/ready/` DB va cacheni tekshiradi. `/health/` jarayon ishlayotganini bildiradi. Bu ikki yo'l HTTP orqali ham ishlaydi; foydalanuvchi sahifalari HTTPSga yo'naltiriladi.

   Django paketi `elonchi` deb nomlangan. Dashboarddagi qo'lda kiritilgan start command ham `python manage.py collectstatic --noinput && gunicorn elonchi.wsgi:application -c gunicorn.conf.py` bo'lishi kerak. `DJANGO_SETTINGS_MODULE` alohida berilgan bo'lsa `elonchi.settings` ishlating. GitHub source: `Shohruh5679/Elonchi`, branch: `main`.
5. Bir marta `python manage.py createsuperuser` ishlating. Avtomatik bootstrap zarur bo'lsa `DJANGO_SUPERUSER_*` ni vaqtincha berib `python manage.py ensure_admin` ishlating va keyin password variable ni o'chiring. Buyruq mavjud hisobni ko'tarmaydi va parolini almashtirmaydi.

6. Botni alohida service/workerda `python telegram_bot.py` bilan ishlating, faqat bitta polling nusxa qoldiring. Bot service uchun web `SITE_URL`, `BOT_TOKEN`, `BOT_API_SECRET` kerak; DB ulanishini berish shart emas. Bot service web uchun `railway.toml` start/predeploy/healthcheck sozlamalarini ishlatmasin: service sozlamalarida config pathni ajrating va start commandni botga almashtiring.

E'londan keyin admin Telegramiga yo'naltirish kerak bo'lsa `ADMIN_TELEGRAM_USERNAME` ni haqiqiy operatorga sozlang.

Boshqa Linux hostingda `Procfile` release va web buyruqlaridan foydalaning. `runserver` production server emas. Python 3.12 qo'llanadi.

## Media va xavfsizlik

Yangi JPG/PNG/WEBP yuklamalar hajm, pixel soni va haqiqiy dekodlash bilan tekshiriladi, JPEGga qayta yoziladi, EXIF/GPS va ortiqcha tarkib olib tashlanadi. Eng katta rasm 5 MiB, bitta e'lon 10 rasm. Ingress request body limitini **55 MiB** dan oshirmang; bu chegarani hostingda ham sozlang.

E'lon rasmlari DB nusxasi orqali ruxsat bilan beriladi. Yashirilgan, bloklangan yoki nashr ruxsati olingan e'lonning rasmini faqat egasi va staff ko'radi. Rasmlarga `no-store` beriladi. Butun `/media/` papkasini Nginx/CDN orqali ochmang: bu ruxsatni chetlab o'tadi. Hozirgi konfiguratsiyada Django e'lon rasmlarini va `SERVE_MEDIA_FILES=True` bo'lsa avatarlarni beradi. Avatarlar doimiy disk talab qiladi; e'lonlarning DB nusxalari PostgreSQL backup hajmiga ham kiradi.

Eski yuklamalar avtomatik qayta kodlanmaydi. Avvalgi production yuklamalarini tekshirib, kerak bo'lsa qayta yuklang. Migratsiya eski `telegram_verified` belgilarini bekor qiladi; foydalanuvchilar qayta tasdiqlashi kerak.

Staffga faqat zarur admin huquqlarini bering. Premium boshqarish uchun `payments.add_premiumorder` va `payments.change_premiumorder` kerak. Production admini uchun kuchli alohida parol ishlating. Agar demo baza ilgari ishlatilgan bo'lsa, `admin` va `user1..user10` kabi demo hisoblarni tekshirib, o'chiring yoki parolini almashtiring; faqat `DEBUG=False` qilish eski parollarni bekor qilmaydi.

## SMTP va chiqarish tekshiruvi

Parol tiklash uchun `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` va `DEFAULT_FROM_EMAIL` ni sozlang. Lokal konsol email backendini productionga ko'chirmang. SPF/DKIM va haqiqiy email yetib borishini tekshiring.

```sh
pip install -r requirements.txt
pip check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check --deploy --fail-level WARNING
python manage.py test --noinput
python -m pip_audit -r requirements.txt
```

Test va auditni CI/staging muhitida bajaring. PostgreSQL testlari uchun alohida test DB yaratish ruxsati talab qilinadi. Chiqarishdan oldin login/logout, ro'yxatdan o'tish, SMTP reset, e'lon yaratish/moderatsiya, yashirilgan rasm, Telegram tasdiqlash va premium aktivlashtirish oqimlarini stagingda sinang. `/ready/` va 5xx uchun monitoring ulang.

## Backup va rollback

Har deploydan oldin PostgreSQL backup va media volume snapshot oling. Kundalik backupni boshqa joyda saqlang, ruxsatlarni cheklang va alohida staging bazada tiklashni tekshiring. Mijoz rasmlari va telefonlari backupda ham shaxsiy ma'lumot hisoblanadi; retention muddatini belgilang.

Railway volume snapshot imkoniyati tarifga bog'liq. U mavjud bo'lmasa, ishlayotgan PostgreSQLdan `pg_dump` bilan backup oling; mijoz vositasi server bilan bir xil yoki yangiroq major versiyada bo'lsin. Backupni alohida bazaga tiklash tekshirilmaguncha production migratsiyasini boshlamang.

Nosoz relizda trafikni oldingi commit/artifactga qaytaring. Migratsiya orqaga mos bo'lmasa yoki ma'lumot o'zgargan bo'lsa, tekshirilgan backup/snapshot asosida DB/media ni birgalikda tiklang. Backup tekshirilmasdan migratsiyalarni orqaga ishlatmang.

Django versiyasi [rasmiy qo'llab-quvvatlash jadvali](https://www.djangoproject.com/download/#supported-versions) bo'yicha 5.2 LTSga yangilangan. Kutubxonalar uchun xavfsizlik auditini CI muntazam bajaradi; deploydan oldin yana tekshiring.
