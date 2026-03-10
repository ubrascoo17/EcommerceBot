from core.entities import User, Product, Order, OrderStatus
from core.interfaces import (
    IUserRepository, IProductRepository,
    ICartRepository, IOrderRepository
)


# ── USER REPO ─────────────────────────────────────────────
class InMemoryUserRepository(IUserRepository):
    def __init__(self):
        self._data: dict[int, User] = {}

    def get(self, telegram_id: int) -> User | None:
        return self._data.get(telegram_id)

    def save(self, user: User) -> None:
        self._data[user.telegram_id] = user


# ── PRODUCT REPO ──────────────────────────────────────────
class InMemoryProductRepository(IProductRepository):
    def __init__(self):
        self._data: dict[int, Product] = {}
        self._load_defaults()

    def get_by_id(self, product_id: int) -> Product | None:
        return self._data.get(product_id)

    def get_by_category(self, category: str) -> list[Product]:
        return [p for p in self._data.values() if p.category == category and p.is_available()]

    def search(self, query: str) -> list[Product]:
        q = query.lower()
        return [
            p for p in self._data.values()
            if q in p.name.lower() or q in p.brand.lower() or q in p.description.lower()
        ]

    def save(self, product: Product) -> None:
        self._data[product.id] = product

    def all(self) -> list[Product]:
        return list(self._data.values())

    def _load_defaults(self):
        """Boshlang'ich mahsulotlar"""
        defaults = [
            Product(id=1, name="Samsung Galaxy A55", category="telefonlar",
                    brand="Samsung", price=4_500_000, discount_price=4_200_000,
                    stock=10, description="6.6\" ekran, 8GB RAM, 128GB",
                    specs={"RAM": "8GB", "Xotira": "128GB", "Ekran": "6.6\""}),

            Product(id=2, name="iPhone 15", category="telefonlar",
                    brand="Apple", price=12_000_000, stock=5,
                    description="6.1\", A16 chip, 128GB, USB-C",
                    specs={"Chip": "A16", "Xotira": "128GB", "Ekran": "6.1\""}),

            Product(id=3, name="Xiaomi Redmi Note 13", category="telefonlar",
                    brand="Xiaomi", price=2_800_000, discount_price=2_600_000,
                    stock=15, description="6.67\" AMOLED, 6GB RAM, 128GB",
                    specs={"RAM": "6GB", "Xotira": "128GB", "Ekran": "6.67\""}),

            Product(id=4, name="Asus VivoBook 15", category="noutbuklar",
                    brand="Asus", price=8_500_000, discount_price=8_000_000,
                    stock=7, description="15.6\" FHD, Intel i5, 16GB RAM, 512GB SSD",
                    specs={"CPU": "Intel i5", "RAM": "16GB", "SSD": "512GB"}),

            Product(id=5, name="LG Monitor 27\"", category="monitorlar",
                    brand="LG", price=3_200_000, stock=8,
                    description="27\" IPS, 4K UHD, 60Hz",
                    specs={"Ekran": "27\"", "Ruxsat": "4K", "Chastota": "60Hz"}),

            Product(id=6, name="Samsung Muzlatgich 350L", category="maishiy",
                    brand="Samsung", price=6_500_000, discount_price=6_000_000,
                    stock=4, description="350L, No Frost, A++",
                    specs={"Hajm": "350L", "Texnologiya": "No Frost"}),

            Product(id=7, name="LG Kir Yuvish 7kg", category="maishiy",
                    brand="LG", price=5_200_000, discount_price=4_900_000,
                    stock=6, description="7kg, 1400 ayl/min, Inverter",
                    specs={"Yuklash": "7kg", "Motor": "Inverter"}),

            Product(id=8, name="Midea Konditsioner 9000 BTU", category="maishiy",
                    brand="Midea", price=4_100_000, stock=12,
                    description="9000 BTU, Inverter, Wi-Fi",
                    specs={"BTU": "9000", "Tur": "Inverter", "Boshqaruv": "Wi-Fi"}),
        ]
        for p in defaults:
            self._data[p.id] = p


# ── CART REPO ─────────────────────────────────────────────
class InMemoryCartRepository(ICartRepository):
    def __init__(self):
        self._data: dict[int, dict[int, int]] = {}
        # { user_id: { product_id: qty } }

    def add(self, user_id: int, product_id: int, qty: int = 1) -> None:
        if user_id not in self._data:
            self._data[user_id] = {}
        self._data[user_id][product_id] = self._data[user_id].get(product_id, 0) + qty

    def remove(self, user_id: int, product_id: int) -> None:
        if user_id in self._data:
            self._data[user_id].pop(product_id, None)

    def clear(self, user_id: int) -> None:
        self._data.pop(user_id, None)

    def get_items(self, user_id: int) -> dict[int, int]:
        return self._data.get(user_id, {})


# ── ORDER REPO ────────────────────────────────────────────
class InMemoryOrderRepository(IOrderRepository):
    def __init__(self):
        self._data:    list[Order] = []
        self._counter: int        = 1

    def save(self, order: Order) -> Order:
        order.order_id = self._counter
        self._counter += 1
        self._data.append(order)
        return order

    def get_by_user(self, user_id: int) -> list[Order]:
        return [o for o in self._data if o.user_id == user_id]

    def get_all(self) -> list[Order]:
        return list(self._data)

    def update_status(self, order_id: int, status: OrderStatus) -> bool:
        for o in self._data:
            if o.order_id == order_id:
                o.status = status
                return True
        return False
