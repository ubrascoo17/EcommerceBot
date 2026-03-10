from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from core.entities import OrderStatus
from core.use_cases import UserService, ProductService, CartService, OrderService
from infrastructure.keyboards import (
    main_menu, admin_menu, cancel_kb, categories_kb,
    products_kb, product_card_kb, cart_kb,
    payment_kb, confirm_order_kb, order_status_kb, CATEGORIES
)

router = Router()


# ── FSM STATES ────────────────────────────────────────────
class OrderStates(StatesGroup):
    waiting_phone   = State()
    waiting_address = State()
    waiting_payment = State()
    confirm         = State()


class AdminStates(StatesGroup):
    waiting_product_name  = State()
    waiting_product_price = State()
    waiting_product_stock = State()
    waiting_product_desc  = State()
    waiting_broadcast     = State()


# ── SERVICES (dependency injection) ──────────────────────
_user_service:    UserService    = None
_product_service: ProductService = None
_cart_service:    CartService    = None
_order_service:   OrderService   = None
_admin_ids:       list[int]      = []


def setup(
    user_svc:    UserService,
    product_svc: ProductService,
    cart_svc:    CartService,
    order_svc:   OrderService,
    admin_ids:   list[int],
):
    global _user_service, _product_service, _cart_service, _order_service, _admin_ids
    _user_service    = user_svc
    _product_service = product_svc
    _cart_service    = cart_svc
    _order_service   = order_svc
    _admin_ids       = admin_ids

# ── START ─────────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message):
    _user_service.get_or_create(message.from_user.id, message.from_user.full_name)
    await message.answer(
        f"Assalomu alaykum, <b>{message.from_user.first_name}</b>! 👋\n\n"
        f"🏪 <b>TechnoShop</b> botiga xush kelibsiz!\n"
        f"Quyidagi tugmalardan birini tanlang 👇",
        reply_markup=main_menu()
    )


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id not in _admin_ids:
        await message.answer("❌ Ruxsat yo'q.")
        return
    await message.answer("⚙️ <b>Admin panel</b>", reply_markup=admin_menu())


@router.message(F.text == "🔙 Asosiy menyu")
async def back_main(message: Message):
    await message.answer("Asosiy menyu 👇", reply_markup=main_menu())


@router.message(F.text == "📞 Bog'lanish")
async def contact(message: Message):
    await message.answer(
        "📞 <b>Biz bilan bog'laning</b>\n\n"
        "📱 Telefon: +998 90 123 45 67\n"
        "💬 Telegram: @technoshop_uz\n"
        "🕐 Ish vaqti: 09:00 — 18:00"
    )


# ── KATALOG ───────────────────────────────────────────────
@router.message(F.text == "🛍 Katalog")
async def show_catalog(message: Message):
    await message.answer("🛍 Kategoriyani tanlang 👇", reply_markup=categories_kb())


@router.callback_query(F.data.startswith("cat:"))
async def show_category(callback: CallbackQuery):
    cat_key  = callback.data.split(":")[1]
    cat_name = CATEGORIES.get(cat_key, cat_key)
    products = _product_service.get_by_category(cat_key)

    if not products:
        await callback.answer("Hozircha mahsulot yo'q 😔", show_alert=True)
        return

    await callback.message.edit_text(
        f"<b>{cat_name}</b> — {len(products)} ta mahsulot 👇",
        reply_markup=products_kb(products)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("prod:"))
async def show_product(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    p = _product_service.get_by_id(product_id)
    if not p:
        await callback.answer("Mahsulot topilmadi!", show_alert=True)
        return

    if p.has_discount():
        price_text = (f"<s>{p.price:,}</s> ➡️ "
                      f"<b>{p.discount_price:,} so'm</b>").replace(",", " ")
    else:
        price_text = f"<b>{p.price:,} so'm</b>".replace(",", " ")

    specs = "\n".join([f"  • {k}: {v}" for k, v in p.specs.items()])
    text = (
        f"📦 <b>{p.name}</b>\n\n"
        f"💰 {price_text}\n"
        f"🏷 Brand: <b>{p.brand}</b>\n"
        f"📋 {p.description}\n\n"
        f"⚙️ <b>Xususiyatlar:</b>\n{specs}\n\n"
        f"🔢 Omborda: <b>{p.stock} ta</b>"
    )
    await callback.message.edit_text(
        text, reply_markup=product_card_kb(product_id, p.category)
    )
    await callback.answer()


@router.callback_query(F.data == "back:categories")
async def back_categories(callback: CallbackQuery):
    await callback.message.edit_text(
        "🛍 Kategoriyani tanlang 👇",
        reply_markup=categories_kb()
    )
    await callback.answer()


# ── QIDIRUV ───────────────────────────────────────────────
SYSTEM_BUTTONS = {
    "🛍 Katalog", "🛒 Savatcha", "📦 Buyurtmalarim",
    "🔍 Qidiruv", "📞 Bog'lanish", "❌ Bekor qilish",
    "📊 Statistika", "📦 Mahsulot qo'shish", "📋 Buyurtmalar",
    "📢 Xabar yuborish", "🔙 Asosiy menyu",
}


@router.message(F.text == "🔍 Qidiruv")
async def search_start(message: Message):
    await message.answer("🔍 Mahsulot nomini yozing:\n<i>Masalan: Samsung, noutbuk...</i>")


@router.message(F.text & ~F.text.startswith("/") & ~F.text.in_(SYSTEM_BUTTONS))
async def search_handler(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is not None:
        return  # FSM ishlayotgan bo'lsa — qidiruvga kirmaydi

    results = _product_service.search(message.text)
    if not results:
        await message.answer("😔 Hech narsa topilmadi.")
        return
    await message.answer(
        f"🔍 <b>'{message.text}'</b> — {len(results)} ta natija:",
        reply_markup=products_kb(results)
    )

# ── SAVAT ─────────────────────────────────────────────────
@router.callback_query(F.data.startswith("addcart:"))
async def add_to_cart(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    result = _cart_service.add(callback.from_user.id, product_id)
    if result == "ok":
        p = _product_service.get_by_id(product_id)
        await callback.answer(f"✅ {p.name} savatga qo'shildi!", show_alert=True)
    else:
        await callback.answer(result, show_alert=True)


@router.message(F.text == "🛒 Savatcha")
async def show_cart(message: Message):
    user_id = message.from_user.id
    items   = _cart_service.get_items(user_id)

    if not items:
        await message.answer(
            "🛒 <b>Savat bo'sh</b>\n\nKatalogdan mahsulot tanlang 👇",
            reply_markup=categories_kb()
        )
        return

    text = "🛒 <b>Sizning savatingiz:</b>\n\n"
    for p, qty in items:
        subtotal = p.current_price() * qty
        text += (f"• <b>{p.name}</b>\n"
                 f"  {qty} × {p.current_price():,} = "
                 f"<b>{subtotal:,} so'm</b>\n\n").replace(",", " ")
    text += f"💰 <b>Jami: {_cart_service.total(user_id):,} so'm</b>".replace(",", " ")

    await message.answer(text, reply_markup=cart_kb(items))


@router.callback_query(F.data.startswith("cartdel:"))
async def remove_from_cart(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    _cart_service.remove(callback.from_user.id, product_id)

    items = _cart_service.get_items(callback.from_user.id)
    if not items:
        await callback.message.edit_text("🛒 Savat bo'sh.", reply_markup=categories_kb())
    else:
        total = _cart_service.total(callback.from_user.id)
        await callback.message.edit_reply_markup(reply_markup=cart_kb(items))
    await callback.answer("O'chirildi")


@router.callback_query(F.data == "cart:clear")
async def clear_cart(callback: CallbackQuery):
    _cart_service.clear(callback.from_user.id)
    await callback.message.edit_text("🗑 Savat tozalandi.", reply_markup=categories_kb())
    await callback.answer()


# ── BUYURTMA FSM ──────────────────────────────────────────
@router.callback_query(F.data == "cart:checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext):
    if _cart_service.is_empty(callback.from_user.id):
        await callback.answer("Savat bo'sh!", show_alert=True)
        return
    await state.set_state(OrderStates.waiting_phone)
    await callback.message.answer(
        "📞 Telefon raqamingizni kiriting:\n<i>Masalan: +998901234567</i>",
        reply_markup=cancel_kb()
    )
    await callback.answer()


@router.message(OrderStates.waiting_phone)
async def get_phone(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=main_menu())
        return
    if len(message.text.strip()) < 9:
        await message.answer("❗ To'g'ri telefon raqam kiriting!")
        return
    await state.update_data(phone=message.text.strip())
    await state.set_state(OrderStates.waiting_address)
    await message.answer("📍 Yetkazib berish manzilini kiriting:")


@router.message(OrderStates.waiting_address)
async def get_address(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=main_menu())
        return
    await state.update_data(address=message.text.strip())
    await state.set_state(OrderStates.waiting_payment)
    await message.answer("💳 To'lov usulini tanlang:", reply_markup=payment_kb())


@router.callback_query(F.data.startswith("pay:"), OrderStates.waiting_payment)
async def get_payment(callback: CallbackQuery, state: FSMContext):
    pay_map = {
        "naqd":  "💵 Naqd pul",
        "click": "💳 Click",
        "payme": "📱 Payme",
        "nasiya":"📅 Nasiya",
    }
    payment = pay_map[callback.data.split(":")[1]]
    await state.update_data(payment=payment)

    data    = await state.get_data()
    user_id = callback.from_user.id
    items   = _cart_service.get_items(user_id)

    text = "📋 <b>Buyurtmani tasdiqlang:</b>\n\n"
    for p, qty in items:
        text += f"• {p.name} × {qty} = <b>{p.current_price()*qty:,} so'm</b>\n".replace(",", " ")
    text += (
        f"\n💰 <b>Jami: {_cart_service.total(user_id):,} so'm</b>\n\n"
        f"📞 {data['phone']}\n"
        f"📍 {data['address']}\n"
        f"💳 {payment}"
    ).replace(",", " ")

    await state.set_state(OrderStates.confirm)
    await callback.message.edit_text(text, reply_markup=confirm_order_kb())
    await callback.answer()


@router.callback_query(F.data == "order:confirm", OrderStates.confirm)
async def confirm_order(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data  = await state.get_data()
    order = _order_service.create(
        user_id=callback.from_user.id,
        phone=data["phone"],
        address=data["address"],
        payment=data["payment"],
    )
    await state.clear()

    await callback.message.edit_text(
        f"✅ <b>Buyurtma #{order.order_id} qabul qilindi!</b>\n\n"
        f"💰 Jami: <b>{order.total():,} so'm</b>\n"
        f"📍 {order.address}\n"
        f"💳 {order.payment}\n\n"
        f"📦 Tez orada operator bog'lanadi!".replace(",", " ")
    )
    await callback.message.answer("Asosiy menyu 👇", reply_markup=main_menu())

    # Admin ga xabar
    items_text = "\n".join([f"  • {i.product_name} × {i.qty} = {i.subtotal():,} so'm" for i in order.items]).replace(",", " ")
    admin_msg  = (
        f"🛎 <b>Yangi buyurtma #{order.order_id}</b>\n\n"
        f"👤 {callback.from_user.full_name} (<code>{callback.from_user.id}</code>)\n"
        f"📞 {order.phone}\n📍 {order.address}\n💳 {order.payment}\n\n"
        f"{items_text}\n\n"
        f"💰 <b>Jami: {order.total():,} so'm</b>".replace(",", " ")
    )
    for admin_id in _admin_ids:
        try:
            await bot.send_message(admin_id, admin_msg, reply_markup=order_status_kb(order.order_id))
        except Exception:
            pass
    await callback.answer()


@router.callback_query(F.data == "order:cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Buyurtma bekor qilindi.")
    await callback.message.answer("Asosiy menyu 👇", reply_markup=main_menu())
    await callback.answer()


@router.message(F.text == "📦 Buyurtmalarim")
async def my_orders(message: Message):
    orders = _order_service.get_user_orders(message.from_user.id)
    if not orders:
        await message.answer("📦 Hali buyurtma yo'q.")
        return
    text = "📦 <b>Buyurtmalaringiz:</b>\n\n"
    for o in reversed(orders[-10:]):
        text += (f"🔖 <b>#{o.order_id}</b> — {o.status.label()}\n"
                 f"   💰 {o.total():,} so'm | {len(o.items)} ta\n\n").replace(",", " ")
    await message.answer(text)

# ── ADMIN ─────────────────────────────────────────────────
@router.message(F.text == "📊 Statistika")
async def statistics(message: Message):
    if message.from_user.id not in _admin_ids:
        return
    all_orders = _order_service.get_all()
    done       = [o for o in all_orders if o.status == OrderStatus.DONE]
    new        = [o for o in all_orders if o.status == OrderStatus.NEW]
    revenue    = sum(o.total() for o in done)

    await message.answer(
        "📊 <b>Statistika</b>\n\n"
        f"🛒 Jami buyurtma: <b>{len(all_orders)}</b>\n"
        f"🆕 Yangi: <b>{len(new)}</b>\n"
        f"✅ Yakunlangan: <b>{len(done)}</b>\n\n"
        f"💰 Tushum: <b>{revenue:,} so'm</b>".replace(",", " ")
    )


@router.message(F.text == "📋 Buyurtmalar")
async def all_orders(message: Message):
    if message.from_user.id not in _admin_ids:
        return
    orders = _order_service.get_all()
    if not orders:
        await message.answer("Buyurtma yo'q.")
        return
    for o in reversed(orders[-15:]):
        items_text = ", ".join([f"{i.product_name}×{i.qty}" for i in o.items])
        await message.answer(
            f"🔖 <b>#{o.order_id}</b> — {o.status.label()}\n"
            f"📞 {o.phone} | 📍 {o.address}\n"
            f"💳 {o.payment}\n"
            f"🛒 {items_text}\n"
            f"💰 <b>{o.total():,} so'm</b>".replace(",", " "),
            reply_markup=order_status_kb(o.order_id)
        )


@router.callback_query(F.data.startswith("setstatus:"))
async def set_status(callback: CallbackQuery, bot: Bot):
    if callback.from_user.id not in _admin_ids:
        await callback.answer("❌ Ruxsat yo'q", show_alert=True)
        return
    _, order_id_str, status_val = callback.data.split(":")
    order_id = int(order_id_str)
    status   = OrderStatus(status_val)
    success  = _order_service.update_status(order_id, status)

    if success:
        await callback.answer(f"✅ #{order_id} → {status.label()}", show_alert=True)
        # Userga xabar
        orders = _order_service.get_all()
        order  = next((o for o in orders if o.order_id == order_id), None)
        if order:
            try:
                await bot.send_message(
                    order.user_id,
                    f"🔔 <b>Buyurtma #{order_id}</b>\nYangi holat: <b>{status.label()}</b>"
                )
            except Exception:
                pass
    else:
        await callback.answer("❌ Buyurtma topilmadi", show_alert=True)


@router.message(F.text == "📦 Mahsulot qo'shish")
async def add_product_start(message: Message, state: FSMContext):
    if message.from_user.id not in _admin_ids:
        return
    await state.set_state(AdminStates.waiting_product_name)
    await message.answer("📦 Mahsulot nomi:", reply_markup=cancel_kb())


@router.message(AdminStates.waiting_product_name)
async def add_product_name(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=admin_menu())
        return
    await state.update_data(name=message.text)
    await state.set_state(AdminStates.waiting_product_price)
    await message.answer("💰 Narxi (faqat raqam):")


@router.message(AdminStates.waiting_product_price)
async def add_product_price(message: Message, state: FSMContext):
    try:
        price = int(message.text.replace(" ", ""))
    except ValueError:
        await message.answer("❗ Faqat raqam kiriting!")
        return
    await state.update_data(price=price)
    await state.set_state(AdminStates.waiting_product_stock)
    await message.answer("🔢 Ombordagi miqdor:")


@router.message(AdminStates.waiting_product_stock)
async def add_product_stock(message: Message, state: FSMContext):
    try:
        stock = int(message.text)
    except ValueError:
        await message.answer("❗ Faqat raqam kiriting!")
        return
    await state.update_data(stock=stock)
    await state.set_state(AdminStates.waiting_product_desc)
    await message.answer("📝 Qisqacha tavsif:")


@router.message(AdminStates.waiting_product_desc)
async def add_product_desc(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=admin_menu())
        return
    data = await state.get_data()
    from core.entities import Product
    all_products = _product_service.all()
    new_id       = max(p.id for p in all_products) + 1 if all_products else 1
    new_product  = Product(
        id=new_id, name=data["name"],
        category="telefonlar", brand="—",
        price=data["price"], stock=data["stock"],
        description=message.text, specs={}
    )
    _product_service.add_product(new_product)
    await state.clear()
    await message.answer(
        f"✅ <b>{data['name']}</b> qo'shildi!\n"
        f"ID: #{new_id} | Narx: {data['price']:,} so'm".replace(",", " "),
        reply_markup=admin_menu()
    )


@router.message(F.text == "📢 Xabar yuborish")
async def broadcast_start(message: Message, state: FSMContext):
    if message.from_user.id not in _admin_ids:
        return
    await state.set_state(AdminStates.waiting_broadcast)
    await message.answer("📢 Yuboriladigan xabarni kiriting:", reply_markup=cancel_kb())


@router.message(AdminStates.waiting_broadcast)
async def broadcast_send(message: Message, state: FSMContext, bot: Bot):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=admin_menu())
        return
    await state.clear()
    orders  = _order_service.get_all()
    user_ids = list({o.user_id for o in orders})
    sent, failed = 0, 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, f"📢 <b>TechnoShop:</b>\n\n{message.text}")
            sent += 1
        except Exception:
            failed += 1
    await message.answer(
        f"✅ Yuborildi: {sent}\n❌ Xato: {failed}",
        reply_markup=admin_menu()
    )