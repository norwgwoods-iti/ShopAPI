from typing import TypeVar

from sqlalchemy import Select, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.core.dependencies import PaginationDep

T = TypeVar("T")

async def paginate_scalars(
        *,
        session: AsyncSession,
        query: Select[tuple[T]],
        pagination: PaginationDep,
) -> tuple[list[T], int]:

    count_query = select(func.count()).select_from(
        query.order_by(None).options().subquery()
    )
    total = await session.scalar(count_query) or 0

    pagination_query = query.offset(
        pagination.offset
    ).limit(pagination.page_size)

    items = list(
        (await session.scalars(pagination_query)).all()
    )

    return items, total
