# services/order_service.py
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional


class OrderStatus(Enum):
    PROCESSING = "Processing ⏳"
    SHIPPED = "Shipped 🚚"
    DELIVERED = "Delivered ✅"
    CANCELLED = "Cancelled ❌"


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_name: str
    item: str
    status: OrderStatus
    eta: str


class OrderRepository:
    def __init__(self) -> None:
        self._orders: Dict[str, Order] = {
            "101": Order("101", "Aarav Sharma", "Wireless Keyboard", OrderStatus.SHIPPED, "Tomorrow, 5:00 PM"),
            "102": Order("102", "Priya Nair", "27-inch Monitor", OrderStatus.PROCESSING, "In 3 days"),
            "103": Order("103", "Rohan Verma", "USB-C Hub", OrderStatus.DELIVERED, "Delivered"),
            "104": Order("104", "Meera Krishnan", "Ergonomic Chair", OrderStatus.CANCELLED, "N/A"),
        }

    def get_by_id(self, order_id: str) -> Optional[Order]:
        return self._orders.get(order_id.strip().lstrip("#"))