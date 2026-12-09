from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4

from shopapi.models import CategoryModel
from tests.utils.payloads import make_category_payload




async def create_category(
        db_session: AsyncSession,
        *,
        name: str = "Test category",
        slug: str = "test-category"
) -> CategoryModel:
    payload = make_category_payload(
        name=name,
        slug=slug
    )
    category = CategoryModel(**payload)
    db_session.add(category)
    await db_session.flush()

    return category


async def create_list_categories(
        db_session: AsyncSession,
        count: int = 5
) -> list[CategoryModel]:
    categories = []
    for _ in range(count):
        suffix = uuid4().hex[:8]
        category = await create_category(
            db_session=db_session,
            name=f"Test category {suffix}",
            slug=f"test-category-{suffix}",
        )
        categories.append(category)

    return categories
