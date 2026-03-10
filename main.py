import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN, ADMIN_IDS
from keep_alive import keep_alive

from core.use_cases import UserService, ProductService, CartService, OrderService
from infrastructure.memory_repo import (
    InMemoryUserRepository,
    InMemoryProductRepository,
    InMemoryCartRepository,
    InMemoryOrderRepository,
)
from infrastructure import handlers

logging.basicConfig(level=logging.INFO)


async def main():
    # ── REPOSITORIES ──────────────────────────────────────
    user_repo    = InMemoryUserRepository()
    product_repo = InMemoryProductRepository()
    cart_repo    = InMemoryCartRepository()
    order_repo   = InMemoryOrderRepository()

    # ── SERVICES ──────────────────────────────────────────
    user_svc    = UserService(user_repo)
    product_svc = ProductService(product_repo)
    cart_svc    = CartService(cart_repo, product_repo)
    order_svc   = OrderService(order_repo, cart_repo, product_repo)

    # ── HANDLERS GA ULASH ─────────────────────────────────
    handlers.setup(
        user_svc=user_svc,
        product_svc=product_svc,
        cart_svc=cart_svc,
        order_svc=order_svc,
        admin_ids=ADMIN_IDS,
    )

    # ── BOT ───────────────────────────────────────────────
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    dp.include_router(handlers.router)

    keep_alive()  # Replit uxlab qolmasin

    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    asyncio.run(main())
