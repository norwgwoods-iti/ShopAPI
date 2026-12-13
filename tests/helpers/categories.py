from typing import Any

from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4

from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from tests.utils.payloads import make_category_payload
from tests.utils.parsing import parse_response_schema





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


async def get_category_parsed(
        client: AsyncClient,
        api_path,
        *,
        category_id: int = 1,
        schema: type[BaseModel] = CategoryResponseSchema,
        status_code: int = 200,
):
    response = await client.get(
        url=api_path("get_category_by_id", category_id=category_id),
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
    return parsed


async def patch_category_parsed(
        client: AsyncClient,
        api_path,
        *,
        category_id: int = 1,
        payload: dict[str, Any],
        schema: type[BaseModel] = CategoryResponseSchema,
        status_code: int = 200,
):
    response = await client.patch(
        url=api_path(
            "admin_patch_category",
            category_id=category_id
        ),
        json=payload,
    )
    return parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
