import re
from typing import Any
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.routing import NoMatchFound

from shopapi.models import ProductModel
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail
from tests.helpers.db import read_db_pkey_or_none


ROUTE_NAME = "admin_delete_product"


async def _delete_product(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        )
    )
    assert response.status_code == 204, response.text
    assert not response.content, response.content


@pytest.mark.delete_product
async def test_delete_product_success(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    await _delete_product(
        admin_client=admin_client,
        product=product,
        api_path=api_path,
    )
    response_get = await admin_client.get(
        url=api_path(
            "get_product_item",
            product_id=product.id
        )
    )
    assert_exception_error_detail(
        response=response_get,
        expected_status_code=404,
        message_error=f"Product with id='{product.id}' not found"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_success_db(
        admin_client: AsyncClient,
        product: ProductModel,
        db_session: AsyncSession,
        api_path,
):
    await _delete_product(
        admin_client=admin_client,
        product=product,
        api_path=api_path,
    )
    msg = f"Product with id='{product.id}' not found in DB"
    with pytest.raises(
        AssertionError,
        match=re.escape(msg),
    ):
        await read_db_pkey_or_none(
            session=db_session,
            model=ProductModel,
            primary_key=product.id,
        )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_incorrect_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    product_id = 999999
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id
        )
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Product with id='{product_id}' not found",
    )


@pytest.mark.delete_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "product_id",
    [
        pytest.param(1.5, id="product_id-float-value"),
        pytest.param("test!@#", id="product_id-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="product_id-whitespace-value"),
        pytest.param(True, id="product_id-boolean-value"),
        pytest.param(None, id="product_id-None-value"),
        pytest.param([], id="product_id-list-value"),
        pytest.param({}, id="product_id-dict-value")
    ]
)
async def test_delete_product_id_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        product_id: Any,
        api_path,
):
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id
        )
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_without_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    msg = 'No route exists for name "admin_delete_product" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=re.escape(msg),
    ):
        await admin_client.delete(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_unauthorized(
        client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        )
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_invalid_token(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await admin_client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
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


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_user_token(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await auth_client.delete(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )