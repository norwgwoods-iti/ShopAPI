from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from shopapi.models.enums import OrderStatus


class OrderResponseSchema(BaseModel):
    id: int
    status: OrderStatus
    total_amount: Decimal
    created_at: datetime
    order_items: list[OrderItemResponseSchema]

    model_config = ConfigDict(from_attributes=True)


class OrderItemResponseSchema(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class AdminOrdersResponseSchema(BaseModel):
    id: int
    user_id: int
    user_email: str
    status: OrderStatus
    total_amount: Decimal
    created_at: datetime
    order_items: list[OrderItemResponseSchema]

    model_config = ConfigDict(from_attributes=True)


class AdminUpdateOrderStatusSchema(BaseModel):
    status: OrderStatus