from abc import ABC, abstractmethod
from typing import Optional
from core.entities import User, Product, Order, OrderStatus


# ── USER REPOSITORY ───────────────────────────────────────
class IUserRepository(ABC):

    @abstractmethod
    def get(self, telegram_id: int) -> Optional[User]:
        ...

    @abstractmethod
    def save(self, user: User) -> None:
        ...


# ── PRODUCT REPOSITORY ────────────────────────────────────
class IProductRepository(ABC):

    @abstractmethod
    def get_by_id(self, product_id: int) -> Optional[Product]:
        ...

    @abstractmethod
    def get_by_category(self, category: str) -> list[Product]:
        ...

    @abstractmethod
    def search(self, query: str) -> list[Product]:
        ...

    @abstractmethod
    def save(self, product: Product) -> None:
        ...

    @abstractmethod
    def all(self) -> list[Product]:
        ...


# ── CART REPOSITORY ───────────────────────────────────────
class ICartRepository(ABC):

    @abstractmethod
    def add(self, user_id: int, product_id: int, qty: int = 1) -> None:
        ...

    @abstractmethod
    def remove(self, user_id: int, product_id: int) -> None:
        ...

    @abstractmethod
    def clear(self, user_id: int) -> None:
        ...

    @abstractmethod
    def get_items(self, user_id: int) -> dict[int, int]:
        """{ product_id: qty }"""
        ...


# ── ORDER REPOSITORY ──────────────────────────────────────
class IOrderRepository(ABC):

    @abstractmethod
    def save(self, order: Order) -> Order:
        ...

    @abstractmethod
    def get_by_user(self, user_id: int) -> list[Order]:
        ...

    @abstractmethod
    def get_all(self) -> list[Order]:
        ...

    @abstractmethod
    def update_status(self, order_id: int, status: OrderStatus) -> bool:
        ...