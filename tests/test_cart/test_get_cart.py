import pytest
from httpx import AsyncClient

from decimal import Decimal
from typing import Any

from shopapi.models import CartModel, ProductModel
from shopapi.schemas.cart import CartListResponseSchema
from tests.utils.parsing import parse_response_schema, assert_exception_error_detail
from tests.helpers.cart import get_cart_parsed
from tests.helpers.auth import make_random_credentials, register_login_user_parsed
from tests.schemas import StrictCartListResponse


ROUTE_NAME = "get_cart"


@pytest.mark.get_cart
async def test_get_cart_response_contract(
        auth_client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path,
        schema=StrictCartListResponse
    )
    assert len(parsed.items) > 0


@pytest.mark.get_cart
async def test_get_cart_field_keeps_two_decimals(
        auth_client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total_amount.as_tuple().exponent == -2
    for item in parsed.items:
        assert item.unit_price.as_tuple().exponent == -2
        assert item.subtotal.as_tuple().exponent == -2


@pytest.mark.get_cart
async def test_get_cart_success_get_response(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
        product: ProductModel,
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path,
    )
    exceeds_subtotal = cart_with_one_product.quantity * product.price
    assert exceeds_subtotal == parsed.total_amount

    (item,) = parsed.items
    assert item.id == cart_with_one_product.id
    assert item.product_id == product.id
    assert item.name == product.name
    assert item.unit_price == product.price
    assert item.quantity == cart_with_one_product.quantity
    assert item.subtotal == exceeds_subtotal


@pytest.mark.get_cart
async def test_get_cart_success_payload(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path,
        cart_with_one_product: CartModel,
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.product_id == product.id
        assert item.quantity == post_cart_payload["quantity"]


@pytest.mark.get_cart
async def test_get_cart_empty(
        auth_client: AsyncClient,
        api_path
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total_amount == 0
    assert parsed.items == [] or None


@pytest.mark.get_cart
async def test_get_cart_unit_price(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
        cart_with_one_product: CartModel,
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.unit_price == product.price


@pytest.mark.get_cart
async def test_get_cart_name(
        auth_client: AsyncClient,
        cart_with_one_product,
        product: ProductModel,
        api_path
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.name == product.name


@pytest.mark.get_cart
async def test_get_cart_subtotal(
        auth_client: AsyncClient,
        post_cart_payload: dict[str, Any],
        product: ProductModel,
        api_path
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    execute_subtotal = int(post_cart_payload["quantity"]) * int(product.price)
    for item in parsed.items:
        assert item.subtotal == execute_subtotal


@pytest.mark.get_cart
async def test_get_cart_total_amount_one_product(
        auth_client: AsyncClient,
        product: ProductModel,
        cart_with_one_product: CartModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    execute_subtotal = int(post_cart_payload["quantity"]) * int(product.price)
    assert parsed.total_amount == execute_subtotal


@pytest.mark.get_cart
async def test_get_cart_total_amount_many_products(
        auth_client: AsyncClient,
        cart_with_many_products: list[CartModel],
        products: list[ProductModel],
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    expected_parsed_total_amount = sum(
        (item.unit_price * item.quantity for item in parsed.items),
        start=Decimal("0.00")
    )
    expected_total_amount = [p.price * post_cart_payload["quantity"] for p in products]

    assert parsed.total_amount == sum(expected_total_amount) == expected_parsed_total_amount


@pytest.mark.get_cart
async def test_get_cart_assert_unit_price(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path,
        cart_with_one_product: CartModel
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    (item,) = parsed.items
    assert item.unit_price == product.price


@pytest.mark.get_cart
async def test_get_cart_isolated_between_users(
        auth_client: AsyncClient,
        api_path,
        client: AsyncClient,
        cart_with_one_product: CartModel,
):
    parsed_auth_client_cart = await get_cart_parsed(
        client=auth_client,
        api_path=api_path
    )
    assert len(parsed_auth_client_cart.items) > 0

    new_user_crd = make_random_credentials()
    await register_login_user_parsed(
        client=client,
        api_path=api_path,
        payload=new_user_crd
    )
    parsed_new_user_cart = await get_cart_parsed(
        client=client,
        api_path=api_path
    )
    assert parsed_new_user_cart.total_amount == 0
    assert len(parsed_new_user_cart.items) == 0


""" Authorization Test """
@pytest.mark.get_cart
@pytest.mark.negative
async def test_cart_unauthorized(
        client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel,
):
    response = await client.get(
        url=api_path(ROUTE_NAME),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_cart
@pytest.mark.negative
async def test_cart_invalid_token(
        auth_client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        headers={
            "Authorization": "invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_cart
async def test_cart_product_admin_token(
        admin_client: AsyncClient,
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await get_cart_parsed(
        client=admin_client,
        api_path=api_path,
    )
    assert parsed.total_amount == 0
    assert len(parsed.items) == 0
