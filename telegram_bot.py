import asyncio
import os
import logging
from urllib.parse import urlparse

import aiohttp
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SITE_URL = os.getenv("SITE_URL", "http://127.0.0.1:8000").rstrip("/")
BOT_API_SECRET = os.getenv("BOT_API_SECRET", "")
logger = logging.getLogger(__name__)

router = Router()


async def post_to_site(path, payload):
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
            async with session.post(
                f"{SITE_URL}{path}",
                json=payload,
                headers={"X-Bot-Secret": BOT_API_SECRET},
                allow_redirects=False,
            ) as response:
                data = await response.json()
                return response.status, data if isinstance(data, dict) else {}
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        logger.warning("Site API request failed for %s", path)
        return 503, {"ok": False, "error": "site_unavailable"}


@router.message(CommandStart())
async def start(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer(
            "Elonchi botiga xush kelibsiz! Telegram tasdiqlash uchun /start TOKEN, premium to'lov uchun /start pay_ORDERCODE yuboring."
        )
        return

    token = parts[1].strip()
    if token.startswith("ad_"):
        await confirm_ad_submission(message, token.removeprefix("ad_"))
        return
    if token.startswith("pay_"):
        await confirm_payment(message, token.removeprefix("pay_"))
        return

    payload = {
        "token": token,
        "telegram_user_id": message.from_user.id,
        "telegram_username": message.from_user.username or "",
    }
    status, data = await post_to_site("/telegram/api/verify/", payload)

    if status == 503:
        await message.answer("Sayt bilan aloqa vaqtincha yo'q. Keyinroq qayta urinib ko'ring.")
    elif status == 200 and data.get("ok"):
        await message.answer("Telegram profilingiz muvaffaqiyatli tasdiqlandi.")
    else:
        await message.answer("Token noto'g'ri, eskirgan yoki avval ishlatilgan.")


@router.message(Command("pay"))
async def pay(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Premium to'lov order kodini yuboring: /pay ORDERCODE")
        return
    await confirm_payment(message, parts[1].strip())


async def confirm_payment(message: Message, order_code):
    payload = {
        "order_code": order_code.upper(),
        "telegram_user_id": message.from_user.id,
        "telegram_username": message.from_user.username or "",
    }
    status, data = await post_to_site("/premium/api/telegram-payment/", payload)
    if status == 503:
        await message.answer("Sayt bilan aloqa vaqtincha yo'q. Keyinroq qayta urinib ko'ring.")
    elif status == 200 and data.get("ok"):
        await message.answer(
            "To'lov xabari qabul qilindi. Admin tekshirganidan keyin premium aktiv bo'ladi."
        )
    else:
        await message.answer("Order kodi topilmadi yoki buyurtma allaqachon yopilgan.")


async def confirm_ad_submission(message: Message, ad_id):
    await message.answer(
        f"E'lon #{ad_id} qabul qilindi. Admin tekshirgandan keyin saytga joylanadi."
    )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN .env faylida sozlanmagan.")
    if len(BOT_API_SECRET) < 32:
        raise RuntimeError("BOT_API_SECRET kamida 32 belgili bo'lishi kerak.")
    parsed = urlparse(SITE_URL)
    if parsed.scheme != "https" and not (
        parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}
    ):
        raise RuntimeError("SITE_URL productionda HTTPS bo'lishi kerak.")
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
