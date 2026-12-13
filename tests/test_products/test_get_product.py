from typing import Any

import pytest
from decimal import Decimal
from httpx import AsyncClient
from starlette.routing import NoMatchFound

from tests.schemas import StrictProductResponse
from tests.helpers.products import get_product_parsed

from shopapi.models import ProductModel
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail
from tests.utils.parsing import parse_response_schema


ROUTE_NAME = "get_product_item"


@pytest.mark.get_product_by_id
async def test_get_product_response_contract(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    await get_product_parsed(
        client = auth_client,
        api_path = api_path,
        product_id = product.id,
        schema=StrictProductResponse,
    )


@pytest.mark.get_product_by_id
async def test_get_product_success_id(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    parsed = await get_product_parsed(
        client=auth_client,
        api_path=api_path,
        product_id=product.id
    )
    assert parsed.id == product.id
    assert parsed.category_id == product.category_id
    assert parsed.name == product.name
    assert parsed.description == product.description
    assert parsed.stock == product.stock
    assert parsed.is_active == product.is_active
    assert parsed.price == Decimal(str(product.price))
    assert parsed.created_at == product.created_at


@pytest.mark.get_product_by_id
async def test_get_product_price_keeps_two_decimals(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    parsed = await get_product_parsed(
        client = auth_client,
        api_path = api_path,
        product_id = product.id
    )
    assert parsed.price.as_tuple().exponent == -2


@pytest.mark.get_product_by_id
async def test_get_product_datetime_is_aware(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    parsed = await get_product_parsed(
        client = auth_client,
        api_path = api_path,
        product_id = product.id
    )
    assert parsed.created_at.tzinfo is not None


@pytest.mark.get_product_by_id
@pytest.mark.negative
async def test_get_product_incorrect_id(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    product_id = 9999999
    response = await auth_client.get(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Product with id='{product_id}' not found"
    )


@pytest.mark.get_product_by_id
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
async def test_get_product_invalid_types_id(
        admin_client: AsyncClient,
        product: ProductModel,
        product_id: Any,
        api_path,
):
    response = await admin_client.get(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id
        ),
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.get_product_by_id
@pytest.mark.negative
async def test_get_product_without_id(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    msg = 'No route exists for name "get_product_item" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=msg,
    ):
        await auth_client.get(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.get_product_by_id
@pytest.mark.negative
async def test_get_product_unauthorized(
        client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await client.get(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_product_by_id
@pytest.mark.negative
async def test_get_product_invalid_token(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await auth_client.get(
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


@pytest.mark.get_product_by_id
async def test_get_product_admin_token(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await admin_client.get(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
    )
    parse_response_schema(
        response=response,
        schema=StrictProductResponse,
        expected_status_code=200
    )