from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CategoryModel


async def create_category(
        db_session: AsyncSession,
        *,
        name: str = "Test category",
        slug: str = "test-category"
) -> CategoryModel:
    category = CategoryModel(
        name=name,
        slug=slug,
    )
    db_session.add(category)
    await db_session.flush()

    return category