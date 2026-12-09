from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


from shopapi.core.dependencies import PaginationParams
from shopapi.db.pagination import paginate_scalars
from shopapi.models import CategoryModel, ProductModel
from shopapi.schemas.category import CategoryResponseSchema
from shopapi.schemas.pagination import PaginationResponse
from shopapi.schemas.product import ProductResponseSchema


async def list_products_paginated(
        *,
        session: AsyncSession,
        pagination: PaginationParams,
        category_id: int | None = None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        search: str | None = None,
        sort_by: Literal["name", "slug"] = "name",
        order: Literal["asc", "desc"] = "asc",
) -> PaginationResponse[ProductResponseSchema]:
    if min_price is not None and max_price is not None:
        if min_price > max_price:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={
                    "message": "The minimum price must be less than the maximum price"
                }
            )
    query = (
        select(ProductModel)
        .where(ProductModel.is_active.is_(True))
    )
    if category_id is not None:
        query = query.where(
            ProductModel.category_id == category_id
    )
    if min_price is not None:
        query = query.where(
            ProductModel.price >= min_price
        )
    if max_price is not None:
        query = query.where(
            ProductModel.price <= max_price
        )
    if search is not None:
        normalized = search.strip()
        if normalized:
            query = query.where(
                ProductModel.name.ilike(f"%{normalized}%")
            )
    sort_column = {
        "price": ProductModel.price,
        "name": ProductModel.name,
        "created_at": ProductModel.created_at,
    }[sort_by]

    if order == "asc":
        query = query.order_by(sort_column.asc(), ProductModel.id.asc())
    else:
        query = query.order_by(sort_column.desc(), ProductModel.id.desc())

    items, total = await paginate_scalars(
        session=session,
        query=query,
        pagination=pagination,
    )

    return PaginationResponse[ProductResponseSchema](
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        items=items,
    )