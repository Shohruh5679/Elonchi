import asyncio
import os

import aiohttp
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SITE_URL = os.getenv("SITE_URL", "http://127.0.0.1:8000").rstrip("/")
SECRET_KEY = os.getenv("SECRET_KEY", "")

router = Router()


async def post_to_site(path, payload):
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{SITE_URL}{path}",
            json=payload,
            headers={"X-Site-Secret": SECRET_KEY},
            timeout=20,
        ) as response:
            return response.status, await response.json()


@router.message(CommandStart())
async def start(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer(
            "Telegram tasdiqlash uchun /start TOKEN, premium to'lov uchun /start pay_ORDERCODE yuboring."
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

    if status == 200 and data.get("ok"):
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
    if status == 200 and data.get("ok"):
        await message.answer(
            "To'lov xabari qabul qilindi. Admin tekshirganidan keyin premium aktiv bo'ladi."
        )
    else:
        await message.answer("Order kodi topilmadi yoki buyurtma allaqachon yopilgan.")


async def confirm_ad_submission(message: Message, ad_id):
    await message.answer(
        f"Anketa #{ad_id} qabul qilindi. Admin tekshirgandan keyin saytga joylanadi."
    )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN .env faylida sozlanmagan.")
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
