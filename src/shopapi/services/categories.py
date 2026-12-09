from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


from shopapi.core.dependencies import PaginationParams
from shopapi.db.pagination import paginate_scalars
from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from shopapi.schemas.pagination import PaginationResponse


async def list_categories_paginated(
        *,
        session: AsyncSession,
        pagination: PaginationParams,
        search: str | None = None,
        sort_by: Literal["name", "slug"] = "name",
        order: Literal["asc", "desc"] = "asc",
) -> PaginationResponse[CategoryResponseSchema]:

    query = (select(CategoryModel))

    if search is not None:
        normalized = search.strip()
        if normalized:
            query = query.where(
                CategoryModel.name.ilike(f"%{normalized}%")
            )

    sort_column = {
        "name": CategoryModel.name,
        "slug": CategoryModel.slug,
    }[sort_by]

    if order == "asc":
        query = query.order_by(sort_column.asc(), CategoryModel.id.asc())
    else:
        query = query.order_by(sort_column.desc(), CategoryModel.id.desc())

    items, total = await paginate_scalars(
        session=session,
        query=query,
        pagination=pagination,
    )

    return PaginationResponse[CategoryResponseSchema](
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        items=items,
    )