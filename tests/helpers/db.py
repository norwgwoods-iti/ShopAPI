from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def fetch_one(
        session: AsyncSession,
        query,
):
    return (
        await session.execute(
            query.execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()


# async def fetch_all(
#         session: AsyncSession,
#         query,
# ):
#     return list(
#         (
#             await session.execute(
#                 query.execution_options(populate_existing=True)
#             )
#         ).scalars().all()
#     )


async def read_db_pkey_or_none(
        session: AsyncSession,
        model,
        primary_key: Any,
):
    obj = await fetch_one(
        session=session,
        query=select(model).where(model.id == primary_key)
    )
    if obj is None:
        model_name = model.__name__.replace("Model", "")
        raise AssertionError(f"{model_name} with id='{primary_key!r}' not found in DB")
    return obj