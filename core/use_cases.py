from core.entities import User, Product, Order, OrderItem, OrderStatus
from core.interfaces import (
    IUserRepository, IProductRepository,
    ICartRepository, IOrderRepository
)


# ── USER USE CASES ────────────────────────────────────────
class UserService:
    def __init__(self, user_repo: IUserRepository):
        self._users = user_repo

    def get_or_create(self, telegram_id: int, full_name: str) -> User:
        user = self._users.get(telegram_id)
        if not user:
            user = User(telegram_id=telegram_id, full_name=full_name)
            self._users.save(user)
        return user


# ── PRODUCT USE CASES ─────────────────────────────────────
class ProductService:
    def __init__(self, product_repo: IProductRepository):
        self._products = product_repo

    def get_by_category(self, category: str) -> list[Product]:
        return self._products.get_by_category(category)

    def get_by_id(self, product_id: int) -> Product | None:
        return self._products.get_by_id(product_id)

    def search(self, query: str) -> list[Product]:
        return self._products.search(query)

    def all(self) -> list[Product]:
        return self._products.all()

    def add_product(self, product: Product) -> None:
        self._products.save(product)


# ── CART USE CASES ────────────────────────────────────────
class CartService:
    def __init__(self, cart_repo: ICartRepository, product_repo: IProductRepository):
        self._cart    = cart_repo
        self._products = product_repo

    def add(self, user_id: int, product_id: int) -> str:
        """Savatga qo'shish. Xato bo'lsa — sabab qaytaradi."""
        product = self._products.get_by_id(product_id)
        if not product:
            return "❌ Mahsulot topilmadi"
        if not product.is_available():
            return "❌ Omborda mahsulot qolmadi"
        self._cart.add(user_id, product_id)
        return "ok"

    def remove(self, user_id: int, product_id: int) -> None:
        self._cart.remove(user_id, product_id)

    def clear(self, user_id: int) -> None:
        self._cart.clear(user_id)

    def get_items(self, user_id: int) -> list[tuple[Product, int]]:
        """[ (Product, qty), ... ] — ko'rsatish uchun qulay"""
        result = []
        for pid, qty in self._cart.get_items(user_id).items():
            product = self._products.get_by_id(pid)
            if product:
                result.append((product, qty))
        return result

    def total(self, user_id: int) -> int:
        return sum(p.current_price() * qty for p, qty in self.get_items(user_id))

    def is_empty(self, user_id: int) -> bool:
        return len(self._cart.get_items(user_id)) == 0


# ── ORDER USE CASES ───────────────────────────────────────
class OrderService:
    def __init__(
        self,
        order_repo:   IOrderRepository,
        cart_repo:    ICartRepository,
        product_repo: IProductRepository,
    ):
        self._orders   = order_repo
        self._cart     = CartService(cart_repo, product_repo)
        self._products = product_repo

    def create(self, user_id: int, phone: str, address: str, payment: str) -> Order | None:
        """Buyurtma yaratish. Savat bo'sh bo'lsa None qaytaradi."""
        items_raw = self._cart.get_items(user_id)
        if not items_raw:
            return None

        items = [
            OrderItem(
                product_id=p.id,
                product_name=p.name,
                qty=qty,
                price=p.current_price(),
            )
            for p, qty in items_raw
        ]

        # Stokdan ayirish
        for p, qty in items_raw:
            p.stock -= qty
            self._products.save(p)

        order = Order(
            order_id=0,  # repo ichida belgilanadi
            user_id=user_id,
            items=items,
            phone=phone,
            address=address,
            payment=payment,
        )
        saved = self._orders.save(order)
        self._cart.clear(user_id)
        return saved

    def get_user_orders(self, user_id: int) -> list[Order]:
        return self._orders.get_by_user(user_id)

    def get_all(self) -> list[Order]:
        return self._orders.get_all()

    def update_status(self, order_id: int, status: OrderStatus) -> bool:
        return self._orders.update_status(order_id, status)
