from enum import Enum

class UserRole(str, Enum):
    USER = 'user'
    ADMIN = 'admin'


class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"