from sqlalchemy.ext.asyncio import AsyncSession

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
