import re
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.routing import NoMatchFound

from shopapi.models import CategoryModel
from tests.utils.parsing import assert_exception_error_detail, assert_validation_error_detail
from tests.helpers.db import read_db_pkey_or_none


ROUTE_NAME = "admin_delete_category"


async def _delete_category(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        )
    )
    assert response.status_code == 204, response.text
    assert not response.content, response.content


@pytest.mark.delete_category
async def test_delete_category_success_db(
        admin_client: AsyncClient,
        category: CategoryModel,
        db_session: AsyncSession,
        api_path,
):
    await _delete_category(
        admin_client=admin_client,
        category=category,
        api_path=api_path,
    )
    msg = f"Category with id='{category.id}' not found in DB"

    with pytest.raises(
            AssertionError,
            match=re.escape(msg)
    ):
        await read_db_pkey_or_none(
            session=db_session,
            model=CategoryModel,
            primary_key=category.id,
        )


@pytest.mark.delete_category
@pytest.mark.negative
async def test_delete_category_incorrect_id(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    category_id = 999999
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id
        )
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Category with id='{category_id}' not found",
    )


@pytest.mark.delete_category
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
async def test_delete_category_id_invalid_types(
        admin_client: AsyncClient,
        category: CategoryModel,
        category_id_value: Any,
        api_path,
):
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id_value
        )
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.delete_category
@pytest.mark.negative
async def test_delete_category_without_cat_id(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    msg = 'No route exists for name "admin_delete_category" and params "".'
    with pytest.raises(
            NoMatchFound,
            match=re.escape(msg)
    ):
        await admin_client.delete(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.delete_category
@pytest.mark.negative
async def test_delete_category_unauthorized(
        client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await client.delete(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        )
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.delete_category
@pytest.mark.negative
async def test_delete_product_invalid_token(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await admin_client.delete(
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


@pytest.mark.delete_category
@pytest.mark.negative
async def test_delete_category_user_token(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    response = await auth_client.delete(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )