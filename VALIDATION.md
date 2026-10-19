# Chiqarish oldidan tekshiruv

Tekshirildi: 2026-10-19. Sinovlar loyihaning alohida lokal bazalarida bajarildi.

## Natijalar

- Elonchi versiyasi PostgreSQL 17.11 va Redis API 7.2.11 bilan 86 ta Django testidan o'tdi; o'tkazib yuborilgan test yo'q. Windowsda Redis protokoli uchun Memurai Developer 4.1.7 ishlatildi. CI Linuxdagi PostgreSQL va Redis bilan sozlangan; CI serveridagi ishga tushirish bu lokal tekshiruvdan alohida.
- Mavjud public IDlar `ELONCHI` prefiksiga o'tkazildi. Login, parol va nashr ruxsatlari saqlanishi, import qilingan IDlar o'zaro to'qnashmasligi hamda migratsiyaning qayta bajarilishi testdan o'tdi. Lokal bazalardan yangilash oldidan backup olindi.
- Sahifalar, admin, SEO metama'lumotlari, demo rasmlar, logo, favicon, ulashish rasmi va Django `elonchi` paketi yangilandi. Gitdagi faol manba fayllarida avvalgi sayt nomlari topilmadi. `collectstatic --clear` eski ulashish rasmini yig'ilgan static katalogdan ham olib tashladi.
- Bir to'lovni parallel aktivlashtirish, bitta e'lon uchun ikkita parallel to'lov, bir Telegram tokenini parallel ishlatish va bitta Telegram hisobini ikki profilga ulash sinovlari o'tdi.
- Uy-joy/transport maydonlari, narx va valyuta filtrlari, nol/manfiy narx, kelajakdagi avtomobil yili, aloqa usuli, faolsiz kategoriya va eski yozuvlarni arxivlash sinovlari o'tdi.
- `makemigrations --check --dry-run`, migratsiyalar, production `collectstatic` va `check --deploy --fail-level WARNING` o'tdi.
- `pip check` muvaffaqiyatli. `pip-audit -r requirements.txt` 34 ta kutubxonada ma'lum zaiflik topmadi. Bu natija audit sanasiga tegishli.
- 320, 360, 390, 430, 600, 768, 1024 va 1440 px o'lchamlar hamda mobil emulyatsiyada 112 ta brauzer tekshiruvi o'tdi. Gorizontal overflow va JavaScript xatolari topilmadi.
- Playwright Chromium va WebKit orqali Pixel 7 va iPhone 13 emulyatsiyasi sinandi: sensorli menyu, portret/landshaft, modal fokus va filtrli sahifalash ishladi. Bu jismoniy telefonlarda o'tkazilgan sinov emas.
- Uy-joy va avtomobil e'lonlari mobil o'lchamdagi brauzerda rasm bilan moderatsiyaga yuborildi. Kategoriyaga mos maydonlar, rasm preview, narx, kontakt va rozilik bosqichlari tekshirildi. Testlar alohida namuna bazada o'tkazildi.
- Harakatni kamaytirish sozlamasi va JavaScriptsiz e'lon formasi tekshirildi.
- `DEBUG=False` bilan HTTPS redirect, secure cookie, CSRF, xavfsizlik headerlari, hashed static fayllar, `/ready/`, ro'yxatdan o'tish, rasm sanitizatsiyasi va moderatsiya ruxsatlari o'tdi.
- Oldingi xavfsizlik tekshiruvida parol tiklash lokal SMTP serveriga haqiqiy SMTP ulanishi orqali oxirigacha sinalgan. Elonchi o'zgarishlarida SMTP transporti o'zgartirilmagan. Tashqi manzilga email yoki Telegram xabari yuborilmadi.

## Live xizmatlarda yakunlanadigan ishlar

Railway hisobi ulandi va GitHub repozitoriyga bog'langan mavjud `web` hamda PostgreSQL servicelari tekshirildi. Hosting tarifini faollashtirish talab qilingani sabab live deploy bajarilmadi; saytning internetda ishlashi hali tasdiqlanmagan.

GitHub repozitoriyasi `Shohruh5679/Elonchi` deb yangilandi. Railway service source ulanishini shu manzilga yangilash urinishini ham `Trial expired` cheklovi blokladi. Tarif faollashgach source `Shohruh5679/Elonchi`, branch `main` va `elonchi.wsgi:application` start commandini tekshirib yangilang.

Deploy davom ettirilganda mavjud PostgreSQL ma'lumotlarini backup qilish, Redis va doimiy media volume ulash, runtime variables hamda domen DNS yozuvlarini sozlash kerak. `.env.production.example` namuna; undagi bo'sh qiymatlar credential emas.

Bot uchun haqiqiy `BOT_TOKEN` va bot nomi, email yetkazish uchun SMTP credential va jo'natuvchi domeni kerak. Bu credentiallar kodga yoki Gitga yozilmaydi. Live SMTP yetib borishi, Telegram bilan foydalanuvchi tasdiqlashi, haqiqiy domen/HTTPS va backupni tiklash hosting sozlangandan keyin tekshiriladi.

Deploy tartibi: [DEPLOYMENT.md](DEPLOYMENT.md). Lokal test vositalari va hisobotlarning ishchi nusxalari `.ui-artifacts/` ichida; ular Git va Railway yuklamasidan chiqarilgan.
