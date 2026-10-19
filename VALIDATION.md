# Chiqarish oldidan tekshiruv

Tekshirildi: 2026-10-19. Sinovlar loyihaning alohida lokal bazalarida bajarildi.

## Natijalar

- PostgreSQL 17.11 va Redis API 7.2.11 bilan 73 ta Django testi o'tdi; o'tkazib yuborilgan test yo'q. Windowsda Redis protokoli uchun Memurai Developer 4.1.7 ishlatildi. CI Linuxdagi PostgreSQL va Redis bilan sozlangan; CI serveridagi ishga tushirish bu lokal tekshiruvdan alohida.
- Bir to'lovni parallel aktivlashtirish, bitta anketa uchun ikkita parallel to'lov, bir Telegram tokenini parallel ishlatish va bitta Telegram hisobini ikki profilga ulash sinovlari o'tdi.
- `makemigrations --check --dry-run`, migratsiyalar, production `collectstatic` va `check --deploy --fail-level WARNING` o'tdi.
- `pip check` muvaffaqiyatli. `pip-audit -r requirements.txt` 34 ta kutubxonada ma'lum zaiflik topmadi. Bu natija audit sanasiga tegishli.
- 320, 360, 390, 430, 600, 768, 820, 1024 va 1440 px o'lchamlarda 116 ta sahifa tekshiruvi o'tdi. Gorizontal overflow va JavaScript xatolari topilmadi.
- Playwright Chromium va WebKit orqali Pixel 7 va iPhone 13 emulyatsiyasi sinandi: sensorli menyu, portret/landshaft, parol ko'rsatish, modal fokus, filtrli sahifalash, like/favorit, rasm preview va anketa bosqichlari ishladi. Bu jismoniy telefonlarda o'tkazilgan sinov emas.
- Harakatni kamaytirish sozlamasi va JavaScriptsiz anketa yuborish formasi tekshirildi.
- `DEBUG=False` bilan HTTPS redirect, secure cookie, CSRF, xavfsizlik headerlari, hashed static fayllar, `/ready/`, ro'yxatdan o'tish, rasm sanitizatsiyasi va moderatsiya ruxsatlari o'tdi.
- Parol tiklash lokal SMTP serveriga haqiqiy SMTP ulanishi orqali oxirigacha sinandi. Tashqi manzilga email yoki Telegram xabari yuborilmadi.

## Live xizmatlarda yakunlanadigan ishlar

Railway hisobi ulandi va GitHub repozitoriyga bog'langan mavjud `web` hamda PostgreSQL servicelari tekshirildi. Hosting tarifini faollashtirish talab qilingani sabab live deploy bajarilmadi. Foydalanuvchi so'roviga ko'ra o'zgarishlar GitHubga topshiriladi; saytning internetda ishlashi hali tasdiqlanmagan.

Deploy davom ettirilganda mavjud PostgreSQL ma'lumotlarini backup qilish, Redis va doimiy media volume ulash, runtime variables hamda domen DNS yozuvlarini sozlash kerak. `.env.production.example` namuna; undagi bo'sh qiymatlar credential emas.

Bot uchun haqiqiy `BOT_TOKEN` va bot nomi, email yetkazish uchun SMTP credential va jo'natuvchi domeni kerak. Bu credentiallar kodga yoki Gitga yozilmaydi. Live SMTP yetib borishi, Telegram bilan foydalanuvchi tasdiqlashi, haqiqiy domen/HTTPS va backupni tiklash hosting sozlangandan keyin tekshiriladi.

Deploy tartibi: [DEPLOYMENT.md](DEPLOYMENT.md). Lokal test vositalari va hisobotlarning ishchi nusxalari `.ui-artifacts/` ichida; ular Git va Railway yuklamasidan chiqarilgan.
