from datetime import datetime, date, time, timedelta
from decimal import Decimal
from typing import Literal, Any

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from shopapi.core.dependencies import PaginationParams
from shopapi.db.pagination import paginate_scalars
from shopapi.models import CartModel, ProductModel, OrderModel, OrderItemModel
from shopapi.models.enums import OrderStatus
from shopapi.schemas.order import OrderItemResponseSchema
from shopapi.schemas.pagination import PaginationResponse


def calculate_total_amount(
        rows: list[tuple[CartModel, ProductModel]],
) -> Decimal:

    total_amount = sum(
        (
            product.price * cart.quantity
            for cart, product in rows
        ),
        start=Decimal("0.00"),
    )
    return total_amount


def get_order_item_response(
        item: OrderItemModel,
) -> OrderItemResponseSchema:
    return OrderItemResponseSchema(
        id=item.id,
        product_id=item.product_id,
        product_name=item.product_name,
        quantity=item.quantity,
        unit_price=item.unit_price,
        subtotal=item.subtotal,
    )


async def list_orders_paginated(
        *,
        session: AsyncSession,
        pagination: PaginationParams,
        schema: type[BaseModel],
        user_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
        order_status: OrderStatus | None = None,
        sort_by: Literal["status", "total_amount", "created_at"] = "created_at",
        order: Literal["desc", "asc"] = "desc",
) -> PaginationResponse[Any]:

    query = (
        select(OrderModel)
        .options(
            selectinload(OrderModel.order_items),
            selectinload(OrderModel.user),
        )
    )
    if user_id is not None:
        query = query.where(
            OrderModel.user_id == user_id
        )
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"message": "date_from cannot be later than date_to"},
            )
    if date_from is not None:
        start_date = datetime.combine(date_from, time.min)
        query = query.where(
            OrderModel.created_at >= start_date
        )
    if date_to is not None:
        end_date = datetime.combine(
            date_to + timedelta(days=1),
            time.min
        )
        query = query.where(
            OrderModel.created_at < end_date
        )
    if search is not None:
        normalized = search.strip()
        if normalized:
            query = query.where(
                OrderModel.order_items.any(
                    OrderItemModel.product_name.ilike(f"%{normalized}%")
                )
            )
    if order_status is not None:
        query = query.where(
            OrderModel.status == order_status
        )
    sort_column = {
        "status": OrderModel.status,
        "total_amount": OrderModel.total_amount,
        "created_at": OrderModel.created_at,
    }[sort_by]

    if order == "asc":
        query = query.order_by(sort_column.asc(), OrderModel.id.asc())
    else:
        query = query.order_by(sort_column.desc(), OrderModel.id.desc())

    items, total = await paginate_scalars(
        session=session,
        query=query,
        pagination=pagination,
    )

    return PaginationResponse[schema](
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        items=items,
    )


ALLOWED_TRANSITIONS = {
        OrderStatus.PENDING: {OrderStatus.CONFIRMED},
        OrderStatus.CONFIRMED: {OrderStatus.SHIPPED},
        OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    }

CANCELLED_TRANSITIONS = {
        OrderStatus.PENDING: {OrderStatus.CANCELLED},
        OrderStatus.CONFIRMED: {OrderStatus.CANCELLED},
    }

def validate_order_status_transition(
        order,
        form_data ,
) -> None:
    if form_data.status in ALLOWED_TRANSITIONS.get(order.status, set()):
        return

    if form_data.status in CANCELLED_TRANSITIONS.get(order.status, set()):
        return

    error_message = {
        OrderStatus.DELIVERED: f"Order with id='{order.id}' already delivered",
        OrderStatus.CANCELLED: f"Order with id='{order.id}' was cancelled",
        OrderStatus.SHIPPED: f"Order with id='{order.id}' was shipped",
    }
    message = error_message.get(
        order.status,
        f"Order with id='{order.id}' cannot transition to '{form_data.status}'",
    )
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={
            "message": message,
        }
    )


async def cancel_order(
    session: AsyncSession,
    order: OrderModel,
) ->None:
    products_ids = sorted({
        item.product_id
        for item in order.order_items
    })

    products = (
        await session.scalars(
            select(ProductModel)
            .where(ProductModel.id.in_(products_ids))
            .order_by(ProductModel.id)
            .with_for_update()
        )
    ).all()

    products_by_id = {
        product.id: product
        for product in products
    }

    for item in order.order_items:
        product = products_by_id[item.product_id]
        product.stock += item.quantity