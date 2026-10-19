release: python manage.py migrate --noinput
web: python manage.py collectstatic --noinput && gunicorn elonchi.wsgi:application -c gunicorn.conf.py
bot: python telegram_bot.py
