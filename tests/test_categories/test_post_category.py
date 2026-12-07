from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from tests.utils.payloads import make_category_payload
from tests.utils.parsing import parse_response_schema
from tests.schemas import StrictCategoryResponse
from tests.helpers.db import read_db_pkey_or_none



async def _add_category_parsed(
        client: AsyncClient,
        payload: dict[str, Any],
        api_path,
        *,
        schema: type[BaseModel] = CategoryResponseSchema,
        status_code: int = 201,
):
    response = await client.post(
        url=api_path("admin_post_category"),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code,
    )
    return parsed


@pytest.mark.post_category
async def test_post_category_response_contract(
        admin_client: AsyncClient,
        api_path,
        post_category_payload: dict[str, Any],
):
    await _add_category_parsed(
        admin_client,
        payload=post_category_payload,
        api_path=api_path,
        schema=StrictCategoryResponse,
    )


@pytest.mark.post_cart
async def test_post_category_success_payload(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path
):
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=post_category_payload,
        api_path=api_path
    )
    assert parsed.name == post_category_payload["name"]
    assert parsed.slug == post_category_payload["slug"]


@pytest.mark.post_cart
async def test_post_category_success_db(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=post_category_payload,
        api_path=api_path
    )
    saved_category = await read_db_pkey_or_none(
        session=db_session,
        model=CategoryModel,
        primary_key=parsed.id,
    )
    assert saved_category.name == parsed.name == post_category_payload["name"]
    assert saved_category.slug == parsed.slug == post_category_payload["slug"]




