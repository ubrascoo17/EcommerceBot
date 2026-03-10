from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from core.entities import Product, Order, OrderStatus


# ── ASOSIY MENYU ──────────────────────────────────────────
def main_menu() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text="🛍 Katalog")
    kb.button(text="🛒 Savatcha")
    kb.button(text="📦 Buyurtmalarim")
    kb.button(text="🔍 Qidiruv")
    kb.button(text="📞 Bog'lanish")
    kb.adjust(2, 2, 1)
    return kb.as_markup(resize_keyboard=True)


def admin_menu() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text="📊 Statistika")
    kb.button(text="📦 Mahsulot qo'shish")
    kb.button(text="📋 Buyurtmalar")
    kb.button(text="📢 Xabar yuborish")
    kb.button(text="🔙 Asosiy menyu")
    kb.adjust(2, 2, 1)
    return kb.as_markup(resize_keyboard=True)


def cancel_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.button(text="❌ Bekor qilish")
    return kb.as_markup(resize_keyboard=True)


# ── KATEGORIYALAR ─────────────────────────────────────────
CATEGORIES = {
    "telefonlar":   "📱 Telefonlar",
    "noutbuklar":   "💻 Noutbuklar",
    "monitorlar":   "🖥 Monitorlar",
    "maishiy":      "🏠 Maishiy Texnika",
    "aksessuarlar": "🎧 Aksessuarlar",
}

def categories_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, name in CATEGORIES.items():
        builder.button(text=name, callback_data=f"cat:{key}")
    builder.adjust(2)
    return builder.as_markup()


# ── MAHSULOTLAR ───────────────────────────────────────────
def products_kb(products: list[Product]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for p in products:
        price = f"{p.current_price():,}".replace(",", " ")
        builder.button(
            text=f"{p.name} — {price} so'm",
            callback_data=f"prod:{p.id}"
        )
    builder.button(text="🔙 Kategoriyalar", callback_data="back:categories")
    builder.adjust(1)
    return builder.as_markup()


# ── MAHSULOT KARTASI ──────────────────────────────────────
def product_card_kb(product_id: int, category: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🛒 Savatga qo'shish", callback_data=f"addcart:{product_id}")
    builder.button(text="🔙 Orqaga", callback_data=f"cat:{category}")
    builder.adjust(1)
    return builder.as_markup()


# ── SAVAT ─────────────────────────────────────────────────
def cart_kb(items: list[tuple[Product, int]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for product, qty in items:
        builder.button(
            text=f"❌ {product.name} ({qty} ta)",
            callback_data=f"cartdel:{product.id}"
        )
    builder.button(text="🗑 Savatni tozalash", callback_data="cart:clear")
    builder.button(text="✅ Buyurtma berish",  callback_data="cart:checkout")
    builder.button(text="🛍 Katalog",          callback_data="back:categories")
    builder.adjust(1)
    return builder.as_markup()


# ── TO'LOV ────────────────────────────────────────────────
def payment_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💵 Naqd pul",      callback_data="pay:naqd")
    builder.button(text="💳 Click",         callback_data="pay:click")
    builder.button(text="📱 Payme",         callback_data="pay:payme")
    builder.button(text="📅 Nasiya",        callback_data="pay:nasiya")
    builder.adjust(2)
    return builder.as_markup()


# ── TASDIQLASH ────────────────────────────────────────────
def confirm_order_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Tasdiqlash",   callback_data="order:confirm")
    builder.button(text="❌ Bekor qilish", callback_data="order:cancel")
    builder.adjust(2)
    return builder.as_markup()


# ── ADMIN: ORDER STATUS ───────────────────────────────────
def order_status_kb(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for status in OrderStatus:
        builder.button(
            text=status.label(),
            callback_data=f"setstatus:{order_id}:{status.value}"
        )
    builder.adjust(2)
    return builder.as_markup()
