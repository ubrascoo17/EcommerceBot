from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


# ── ORDER STATUS ──────────────────────────────────────────
class OrderStatus(Enum):
    NEW        = "new"
    CONFIRMED  = "confirmed"
    DELIVERING = "delivering"
    DONE       = "done"
    CANCELLED  = "cancelled"

    def label(self) -> str:
        labels = {
            "new":        "🆕 Yangi",
            "confirmed":  "✅ Tasdiqlangan",
            "delivering": "🚚 Yetkazilmoqda",
            "done":       "✔️ Yetkazildi",
            "cancelled":  "❌ Bekor qilindi",
        }
        return labels[self.value]


# ── USER ──────────────────────────────────────────────────
@dataclass
class User:
    telegram_id: int
    full_name:   str
    phone:       Optional[str] = None


# ── PRODUCT ───────────────────────────────────────────────
@dataclass
class Product:
    id:             int
    name:           str
    category:       str
    brand:          str
    price:          int
    stock:          int
    description:    str
    discount_price: Optional[int]   = None
    specs:          dict            = field(default_factory=dict)

    def current_price(self) -> int:
        return self.discount_price or self.price

    def has_discount(self) -> bool:
        return self.discount_price is not None

    def is_available(self) -> bool:
        return self.stock > 0


# ── ORDER ITEM ────────────────────────────────────────────
@dataclass
class OrderItem:
    product_id:   int
    product_name: str
    qty:          int
    price:        int

    def subtotal(self) -> int:
        return self.price * self.qty


# ── ORDER ─────────────────────────────────────────────────
@dataclass
class Order:
    order_id: int
    user_id:  int
    items:    list[OrderItem]
    phone:    str
    address:  str
    payment:  str
    status:   OrderStatus = OrderStatus.NEW

    def total(self) -> int:
        return sum(item.subtotal() for item in self.items)