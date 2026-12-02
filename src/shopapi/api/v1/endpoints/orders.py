from fastapi import APIRouter, HTTPException, status, Query, Depends
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from shopapi.models import CartModel, ProductModel, OrderModel, OrderItemModel
from shopapi.schemas.order import OrderResponseSchema, AdminOrdersResponseSchema, \
    AdminUpdateOrderStatusSchema
from shopapi.core.dependencies import CurrentUserDep, get_current_admin, PaginationDep, \
    OrderFilterDep
from shopapi.core.dependencies import SessionDep
from shopapi.schemas.pagination import PaginationResponse
from shopapi.services.orders import calculate_total_amount, list_orders_paginated, get_order_sequence_transitions

admin_router = APIRouter(
    prefix="/admin/orders",
    tags=["Admin-orders"],
    dependencies=[Depends(get_current_admin)],
)


@admin_router.get(
    path="/",
    name="admin_get_orders_list",
    response_model=PaginationResponse[AdminOrdersResponseSchema],
    status_code=status.HTTP_200_OK,
)
async def admin_get_orders(
        session: SessionDep,
        pagination: PaginationDep,
        filters: OrderFilterDep,
        user_id: int | None = Query(default=None, ge=1),
):
    return await list_orders_paginated(
        session=session,
        pagination=pagination,
        schema=AdminOrdersResponseSchema,
        user_id=user_id,
        **filters.model_dump(),
    )


@admin_router.patch(
    path="/{order_id}/status",
    name="order_status",
    response_model=OrderResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def update_order_status(
        session: SessionDep,
        order_id: int,
        form_data: AdminUpdateOrderStatusSchema,
):
    order = (
        await session.execute(
            select(OrderModel)
            .options(selectinload(OrderModel.order_items)
                        .selectinload(OrderItemModel.product))
            .where(OrderModel.id == order_id)
        )
    ).scalar_one_or_none()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Order with id='{order_id}' not found",
            }
        )
    order = get_order_sequence_transitions(
        order=order,
        form_data=form_data,
    )
    order.status = form_data.status
    try:
        await session.commit()
        await session.refresh(order)
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "Could not update status order",
            }
        )from e

    return order




router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.get(
    path="/",
    name="get_orders_list",
    response_model=PaginationResponse[OrderResponseSchema],
    status_code=status.HTTP_200_OK,
)
async def get_orders(
    session: SessionDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    filters: OrderFilterDep,
):
    return await list_orders_paginated(
        session=session,
        pagination=pagination,
        schema=OrderResponseSchema,
        user_id=current_user.id,
        **filters.model_dump(),
    )


@router.post(
    path="/",
    name="post_order",
    response_model=OrderResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
        session: SessionDep,
        current_user: CurrentUserDep,
):
    rows = (
        await session.execute(
            select(CartModel, ProductModel)
            .join(ProductModel, ProductModel.id == CartModel.product_id)
            .where(CartModel.user_id == current_user.id)
            .order_by(ProductModel.id)
            .with_for_update(of=(CartModel, ProductModel))
        )
    ).all()

    if not rows:
        raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "Cart is empty",
                }
            )

    for cart, product in rows:
        if product.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": f"Product with id='{product.id}' is not active",
                }
            )
        if cart.quantity > product.stock:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": (
                        f"Product with id='{product.id}' "
                        "is not available in this quantity"
                    )
                }
            )

    total_amount = calculate_total_amount(rows=rows)

    order = OrderModel(
        user_id=current_user.id,
        total_amount=total_amount,
    )
    session.add(order)
    await session.flush()

    for cart, product in rows:

        order_item = OrderItemModel(
            order_id=order.id,
            product_id=product.id,
            product_name=product.name,
            quantity=cart.quantity,
            unit_price=product.price,
            subtotal=product.price * cart.quantity,
        )
        session.add(order_item)
        product.stock -= cart.quantity
        await session.delete(cart)

    await session.commit()
    await session.refresh(order, attribute_names=["order_items"])

    return order


@router.get(
    path="/",
    name="get_orders_list",
    response_model=PaginationResponse[OrderResponseSchema],
    status_code=status.HTTP_200_OK,
)
async def get_orders(
    session: SessionDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    filters: OrderFilterDep,
):
    return await list_orders_paginated(
        session=session,
        pagination=pagination,
        schema=OrderResponseSchema,
        user_id=current_user.id,
        **filters.model_dump(),
    )


@router.get(
    path="/{order_id}",
    name="get_order",
    response_model=OrderResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def get_order(
        session: SessionDep,
        current_user: CurrentUserDep,
        order_id: int,
):
    order = (
        await session.execute(
            select(OrderModel)
            .options(selectinload(OrderModel.order_items))
            .where(
                OrderModel.user_id == current_user.id,
                OrderModel.id == order_id
            )
        )
    ).scalar_one_or_none()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Order with id='{order_id}' not found",
            }
        )
    return order




"""
{
    "id": 2,
    "status": "pending",
    "total_amount": "900.50",
    "created_at": "2026-12-01T23:08:43.378344+03:00",
    "order_items": [
      {
        "id": 6,
        "product_id": 5,
        "product_name": "Cкрыть",
        "quantity": 1,
        "unit_price": "900.50",
        "subtotal": "900.50"
      }
    ]
  },
"""