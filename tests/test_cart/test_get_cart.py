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
        post_cart_payload: dict[str, Any],
        api_path,
        product
):
    response_post = await auth_client.post(
        url=(api_path("post_cart_item")),
        json=post_cart_payload
    )
    parsed_post = parse_response_schema(
        response=response_post,
        schema=CartListResponseSchema,
        expected_status_code=201
    )
    response_get = await auth_client.get(
        url=(api_path("get_cart"))
    )
    parsed_get = parse_response_schema(
        response=response_get,
        schema=CartListResponseSchema,
        expected_status_code=200,
    )
    assert parsed_post.total_amount == parsed_get.total_amount

    (item_post,) = parsed_post.items
    (item_get,) = parsed_get.items

    assert item_post.id == item_get.id
    assert item_post.product_id == item_get.product_id
    assert item_post.name == item_get.name
    assert item_post.unit_price == item_get.unit_price
    assert item_post.quantity == item_get.quantity
    assert item_post.subtotal == item_get.subtotal


@pytest.mark.get_cart
async def test_get_cart_success_payload(
        auth_client: AsyncClient,
        product,
        post_cart_payload,
        api_path,
        cart_with_one_product: CartModel,
):
    # parsed = await get_cart_parsed(
    #     client=auth_client,
    #     api_path=api_path
    # )
    # for item in parsed.items:
    #     assert item.product_id == product.id
    #     assert item.quantity == post_cart_payload["quantity"]
    response = await auth_client.get(
        url=(api_path("get_cart"))
    )
    print(response.status_code)
    print(response.json())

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
        product,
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
        product,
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
        product,
        cart_with_one_product,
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
async def test_get_cart_assert_unit_price_and_product_price(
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


""" Authorization Check """
@pytest.mark.get_cart
@pytest.mark.negative
async def test_cart_unauthorized(
        client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel,
):
    response = await client.get(
        url=api_path("get_cart"),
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
        url=api_path("get_cart"),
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
        auth_client,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await get_cart_parsed(
        client=admin_client,
        api_path=api_path,
    )
    assert parsed.total_amount == 0
    assert len(parsed.items) == 0
