from typing import Any

import pytest
from httpx import AsyncClient
from starlette.routing import NoMatchFound

from shopapi.schemas.category import CategoryResponseSchema
from tests.schemas import StrictCategoryResponse
from tests.helpers.categories import get_category_parsed

from shopapi.models import CategoryModel
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail
from tests.utils.parsing import parse_response_schema


ROUTE_NAME = "get_category_by_id"


@pytest.mark.get_category_by_id
async def test_get_category_response_contract(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    await get_category_parsed(
        client = auth_client,
        api_path = api_path,
        category_id = category.id,
        schema=StrictCategoryResponse,
    )


@pytest.mark.get_category_by_id
async def test_get_category_success_id(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    parsed = await get_category_parsed(
        client = auth_client,
        api_path = api_path,
        category_id = category.id,
    )
    assert parsed.id == category.id
    assert parsed.name == category.name
    assert parsed.slug == category.slug


@pytest.mark.get_category_by_id
@pytest.mark.negative
async def test_get_category_incorrect_id(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    category_id = 9999999
    response = await auth_client.get(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Category with id='{category_id}' not found"
    )


@pytest.mark.get_category_by_id
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(1.5, id="category_id-float-value"),
        pytest.param("test!@#", id="category_id-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="category_id-whitespace-value"),
        pytest.param(True, id="category_id-boolean-value"),
        pytest.param(None, id="category_id-None-value"),
        pytest.param([], id="category_id-list-value"),
        pytest.param({}, id="category_id-dict-value")
    ]
)
async def test_get_category_invalid_types_id(
        admin_client: AsyncClient,
        category: CategoryModel,
        category_id_value: Any,
        api_path,
):
    response = await admin_client.get(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id_value
        ),
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.get_category_by_id
@pytest.mark.negative
async def test_get_category_without_id(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    msg = 'No route exists for name "get_category_by_id" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=msg,
    ):
        await auth_client.get(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.get_category_by_id
@pytest.mark.negative
async def test_get_category_unauthorized(
        client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await client.get(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_category_by_id
@pytest.mark.negative
async def test_get_category_invalid_token(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await auth_client.get(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        headers={
            "Authorization": "invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_category_by_id
async def test_get_category_admin_token(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await admin_client.get(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
    )
    parse_response_schema(
        response=response,
        schema=CategoryResponseSchema,
        expected_status_code=200
    )