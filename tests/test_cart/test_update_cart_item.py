from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CartModel, UserModel
from shopapi.schemas.cart import CartItemResponseSchema
from tests.schemas import StrictCartItemResponse
from tests.helpers.cart import get_cart_parsed
from tests.utils.parsing import parse_response_schema, assert_exception_error_detail, assert_validation_error_detail
from tests.utils.payloads import make_update_cart_item_payload
from tests.helpers.auth import make_random_credentials, register_login_user_parsed
from tests.helpers.db import read_db_pkey_or_fail



payload = make_update_cart_item_payload()


async def _success_update_cart_item(
        *,
        client: AsyncClient,
        schema: type[BaseModel] = CartItemResponseSchema,
        payload: dict[str, Any],
        cart_item: CartModel,
        api_path,
):
    response_patch = await client.patch(
        url=api_path("patch_cart_item", item_id=cart_item.id),
        json=payload
    )
    parsed_get = parse_response_schema(
        response=response_patch,
        schema=schema,
        expected_status_code=200,
    )
    assert parsed_get.id == cart_item.id
    return parsed_get


@pytest.mark.update_cart_item
async def test_update_cart_response_contract(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await _success_update_cart_item(
        client=auth_client,
        api_path=api_path,
        schema=StrictCartItemResponse,
        cart_item=cart_with_one_product,
        payload=payload
    )
    assert parsed.quantity == payload["quantity"]


@pytest.mark.update_cart_item
async def test_update_cart_bd_success(
        auth_client: AsyncClient,
        user: UserModel,
        db_session: AsyncSession,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await _success_update_cart_item(
        client=auth_client,
        api_path=api_path,
        cart_item=cart_with_one_product,
        payload=payload
    )
    saved_cart = await read_db_pkey_or_fail(
        session=db_session,
        model=CartModel,
        primary_key=cart_with_one_product.id,
    )
    assert saved_cart.user_id == user.id
    assert saved_cart.quantity == parsed.quantity == payload["quantity"]


@pytest.mark.update_cart_item
async def test_update_cart_change_subtotal(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await _success_update_cart_item(
        client=auth_client,
        api_path=api_path,
        cart_item=cart_with_one_product,
        payload=payload,
    )
    assert parsed.subtotal == payload["quantity"] * parsed.unit_price


@pytest.mark.update_cart_item
@pytest.mark.negative
async def test_update_cart_over_exceed_quantity(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    payload = {
        **make_update_cart_item_payload(),
        "quantity": 999999,
    }
    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id=cart_with_one_product.id),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=409,
        message_error="This item is not available in this quantity"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
async def test_update_cart_another_user(
        auth_client: AsyncClient,
        client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    parsed = await get_cart_parsed(
        client=auth_client,
        api_path=api_path,
    )
    assert len(parsed.items) > 0
    (item,) = parsed.items

    new_user_crd = make_random_credentials()
    await register_login_user_parsed(
        client=client,
        api_path=api_path,
        payload=new_user_crd
    )
    response_second_user = await client.patch(
        url=api_path("patch_cart_item", item_id=item.id),
        json=make_update_cart_item_payload()
    )
    assert_exception_error_detail(
        response=response_second_user,
        expected_status_code=404,
        message_error=f"Item with id='{item.id}' not found"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
@pytest.mark.parametrize(
    "quantity_value", [

        pytest.param("3", id="quantity-str_int-value"),
        pytest.param(1.5, id="quantity-float-value"),
        pytest.param("test!@#", id="quantity-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="quantity-str-not-value"),
        pytest.param("", id="quantity-whitespace-value"),
        pytest.param(True, id="quantity-boolean-value"),
        pytest.param(None, id="quantity-None-value"),
        pytest.param([], id="quantity-list-value"),
        pytest.param({}, id="quantity-dict-value"),

    ]
)
async def test_update_cart_invalid_types_quantity(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        quantity_value: Any,
        api_path,
):
    payload = {
        **make_update_cart_item_payload(),
        "quantity": quantity_value,
    }
    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id=cart_with_one_product.id),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
@pytest.mark.parametrize(
    "quantity_value", [

        pytest.param(0, id="quantity-zero-value"),
        pytest.param(-1, id="quantity-negative-value"),

    ]
)
async def test_update_cart_quantity_under_min_value(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        quantity_value: int,
        api_path,
):
    payload = {
        **make_update_cart_item_payload(),
        "quantity": quantity_value,
    }
    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id=cart_with_one_product.id),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
@pytest.mark.parametrize(
    "item_id", [

        pytest.param(1.5, id="product_id-float-value"),
        pytest.param("test!@#", id="product_id-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="product_id-whitespace-value"),
        pytest.param(True, id="product_id-boolean-value"),
        pytest.param(None, id="product_id-None-value"),
        pytest.param([], id="product_id-list-value"),
        pytest.param({}, id="product_id-dict-value"),

    ]
)
async def test_update_cart_id_invalid_types(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        item_id: Any,
        api_path,
):
    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id=item_id),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
@pytest.mark.parametrize(
    "item_id", [

        pytest.param(0, id="quantity-zero-value"),
        pytest.param(-1, id="quantity-negative-value"),

    ]
)
async def test_update_cart_id_under_min_value(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        item_id: int,
        api_path,
):

    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id=item_id),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 1"
    )


@pytest.mark.update_cart_item
@pytest.mark.negative
async def test_update_cart_id_int_as_str(
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):

    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id="1"),
        json=payload
    )
    parse_response_schema(
        response=response,
        expected_status_code=200,
        schema=CartItemResponseSchema,
    )


""" Authorization Check """
@pytest.mark.get_cart
@pytest.mark.negative
async def test_update_cart_unauthorized(
        client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel,
):

    response = await client.patch(
        url=api_path("patch_cart_item", item_id="1"),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_cart
@pytest.mark.negative
async def test_update_cart_invalid_token(
        auth_client: AsyncClient,
        api_path,
        cart_with_one_product: CartModel,
):
    response = await auth_client.patch(
        url=api_path("patch_cart_item", item_id="1"),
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
async def test_update_cart_product_admin_token(
        admin_client: AsyncClient,
        auth_client: AsyncClient,
        cart_with_one_product: CartModel,
        api_path,
):
    await _success_update_cart_item(
        client=auth_client,
        api_path=api_path,
        schema=StrictCartItemResponse,
        cart_item=cart_with_one_product,
        payload=payload
    )
    parsed = await get_cart_parsed(
        client=admin_client,
        api_path=api_path,
    )
    assert parsed.total_amount == 0
    assert len(parsed.items) == 0
