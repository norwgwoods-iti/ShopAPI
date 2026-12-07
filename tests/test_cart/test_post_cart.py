from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import ProductModel, CartModel, UserModel
from shopapi.schemas.cart import CartListResponseSchema
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail
from tests.utils.parsing import parse_response_schema
from tests.helpers.cart import add_product_to_cart_parsed
from tests.helpers.db import read_db_pkey_or_none
from tests.schemas import StrictCartListResponse


@pytest.mark.post_cart
async def test_post_cart_response_contract(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await add_product_to_cart_parsed(
        client=auth_client,
        payload=post_cart_payload,
        api_path=api_path,
        schema=StrictCartListResponse
    )
    assert len(parsed.items) > 0


@pytest.mark.post_cart
async def test_post_cart_success_db(
        auth_client: AsyncClient,
        user: UserModel,
        post_cart_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    parsed = await add_product_to_cart_parsed(
        client=auth_client,
        payload=post_cart_payload,
        api_path=api_path
    )
    (item,) = parsed.items

    saved_cart = await read_db_pkey_or_none(
        session=db_session,
        model=CartModel,
        primary_key=item.id
    )
    assert saved_cart.user_id == user.id
    assert saved_cart.product_id == item.product_id == post_cart_payload["product_id"]
    assert saved_cart.quantity == item.quantity == post_cart_payload["quantity"]


@pytest.mark.post_cart
async def test_post_cart_success_payload(
        auth_client: AsyncClient,
        user: UserModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await add_product_to_cart_parsed(
        client=auth_client,
        payload=post_cart_payload,
        api_path=api_path
    )
    (item,) = parsed.items
    assert parsed.user_id == user.id
    assert item.product_id == post_cart_payload["product_id"]
    assert item.quantity == post_cart_payload["quantity"]


@pytest.mark.post_cart
async def test_post_cart_field_keeps_two_decimals(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await add_product_to_cart_parsed(
        client=auth_client,
        payload=post_cart_payload,
        api_path=api_path
    )
    assert parsed.total_amount.as_tuple().exponent == -2
    for item in parsed.items:
        assert item.unit_price.as_tuple().exponent == -2
        assert item.subtotal.as_tuple().exponent == -2


@pytest.mark.post_cart
async def test_post_cart_success_payload(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    parsed = await add_product_to_cart_parsed(
        client=auth_client,
        payload=post_cart_payload,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.product_id == product.id
        assert item.quantity == post_cart_payload["quantity"]


@pytest.mark.post_cart
@pytest.mark.negative
async def test_post_cart_add_product_again(
        auth_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    payload = {
        **post_cart_payload,
        "quantity": 3,
    }
    parsed_first = await add_product_to_cart_parsed(
        client=auth_client,
        payload=payload,
        api_path=api_path
    )
    (item_first,) = parsed_first.items
    assert item_first.quantity == payload["quantity"]

    parsed_second = await add_product_to_cart_parsed(
        client=auth_client,
        payload=payload,
        api_path=api_path,
        status_code=200
    )
    (item_second,) = parsed_second.items

    assert item_second.quantity == int(item_first.quantity) + payload["quantity"]


@pytest.mark.post_cart
@pytest.mark.negative
async def test_post_cart_incorrect_id(
        admin_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    product_id = 999999
    payload={
        **post_cart_payload,
        "product_id": product_id,
    }
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Product with id='{product_id}' not found",
    )


@pytest.mark.post_cart
@pytest.mark.negative
async def test_post_cart_quantity_exceeds_stock_product(
        admin_client: AsyncClient,
        post_cart_payload: dict[str, Any],
        product: ProductModel,
        api_path
):
    payload = {
        **post_cart_payload,
        "quantity": 999999,
    }
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=409,
        message_error="This item is not available in this quantity"
    )


@pytest.mark.post_cart
@pytest.mark.negative
async def test_post_cart_product_hide(
        admin_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    setattr(product, "is_active", False)
    await db_session.commit()

    payload = {
        **post_cart_payload,
        "product_id": product.id
    }
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=409,
        message_error="This product is not active"
    )


""" Check Field product_id/quantity """
#types
@pytest.mark.post_cart
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name, field_value", [
        pytest.param("product_id",1.5, id="product_id-float-value"),
        pytest.param("product_id","test!@#", id="product_id-str-alphabet-and-symbols-value"),
        pytest.param("product_id","   ", id="product_id-whitespace-value"),
        pytest.param("product_id","", id="product_id-whitespace-value"),
        pytest.param("product_id",True, id="product_id-boolean-value"),
        pytest.param("product_id",None, id="product_id-None-value"),
        pytest.param("product_id",[], id="product_id-list-value"),
        pytest.param("product_id",{}, id="product_id-dict-value"),

        pytest.param("quantity",1.5, id="quantity-float-value"),
        pytest.param("quantity","test!@#", id="quantity-str-alphabet-and-symbols-value"),
        pytest.param("quantity","   ", id="quantity-whitespace-value"),
        pytest.param("quantity","", id="quantity-whitespace-value"),
        pytest.param("quantity",True, id="quantity-boolean-value"),
        pytest.param("quantity",None, id="quantity-None-value"),
        pytest.param("quantity",[], id="quantity-list-value"),
        pytest.param("quantity",{}, id="quantity-dict-value")
    ]
)
async def test_post_cart_field_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        post_cart_payload,
        field_name: str,
        field_value: Any,
        api_path
):
    payload = {
        **post_cart_payload,
        field_name: field_value,
    }
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer"
    )


@pytest.mark.post_cart
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name, field_value", [
        pytest.param("product_id", 0, id="product_id-zero"),
        pytest.param("product_id", -1, id="product_id-negative"),

        pytest.param("quantity", 0, id="quantity-zero"),
        pytest.param("quantity", -1, id="quantity-negative"),
    ]
)
async def test_post_cart_field_under_min_value(
        admin_client: AsyncClient,
        product: ProductModel,
        field_name: str,
        field_value: int,
        post_cart_payload: dict[str, Any],
        api_path
):
    payload = {
        **post_cart_payload,
        field_name: field_value,
    }
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0"
    )


""" Authorization Check """
@pytest.mark.get_products
@pytest.mark.negative
async def test_post_cart_unauthorized(
        client: AsyncClient,
        products: list[ProductModel],
        post_cart_payload: dict[str, Any],
        api_path
):
    response = await client.post(
        url=api_path("post_cart_item"),
        json=post_cart_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_post_cart_invalid_token(
        auth_client: AsyncClient,
        products: list[ProductModel],
        post_cart_payload: dict[str, Any],
        api_path
):
    response = await auth_client.post(
        url=api_path("post_cart_item"),
        headers={
            "Authorization": "invalid-token",
        },
        json=post_cart_payload,
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_products
async def test_post_cart_admin_token(
        admin_client: AsyncClient,
        product: ProductModel,
        post_cart_payload: dict[str, Any],
        api_path
):
    response = await admin_client.post(
        url=api_path("post_cart_item"),
        json=post_cart_payload,
    )
    parse_response_schema(
        response=response,
        schema=CartListResponseSchema,
        expected_status_code=201
    )

