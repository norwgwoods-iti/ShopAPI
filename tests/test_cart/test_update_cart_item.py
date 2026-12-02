from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CartModel
from shopapi.schemas.cart import CartItemResponseSchema
from tests.schemas import StrictCartItemResponse
from tests.helpers.cart import get_cart_parsed
from tests.utils.parsing import parse_response_schema, assert_exception_error_detail
from tests.utils.payloads import make_update_cart_item_payload
from tests.helpers.auth import make_random_credentials, register_login_user_parsed


async def _update_cart_item(
        *,
        client: AsyncClient,
        api_path,
        schema: type[BaseModel] = CartItemResponseSchema,
        payload: dict[str, Any],
):
    parsed_get = await get_cart_parsed(
        client=client,
        api_path=api_path,
    )
    assert len(parsed_get.items) > 0

    (item,) = parsed_get.items
    response_patch = await client.patch(
        url=api_path("patch_cart_item", item_id=item.id),
        json=payload
    )
    print(response_patch.status_code)
    print(response_patch.json())
    parsed_get = parse_response_schema(
        response=response_patch,
        schema=schema,
        expected_status_code=200,
    )
    assert parsed_get.id == item.id
    return parsed_get


@pytest.mark.update_cart_item
async def test_update_cart_response_contract(
        auth_client: AsyncClient,
        cart_with_one_product,
        api_path
):
    payload = make_update_cart_item_payload()
    parsed = await _update_cart_item(
        client=auth_client,
        api_path=api_path,
        schema=StrictCartItemResponse,
        payload=make_update_cart_item_payload()
    )
    assert parsed.quantity == payload["quantity"]


@pytest.mark.update_cart_item
async def test_update_cart_change_subtotal(
        auth_client: AsyncClient,
        cart_with_one_product,
        api_path
):
    payload = make_update_cart_item_payload()
    parsed = await _update_cart_item(
        client=auth_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.subtotal == payload["quantity"] * parsed.unit_price


# @pytest.mark.update_cart_item
# async def test_update_cart_another_user(
#         auth_client: AsyncClient,
#         cart_with_one_product,
#         api_path
# ):
#     payload = make_update_cart_item_payload()
#     parsed = await _update_cart_item(
#         client=auth_client,
#         api_path=api_path,
#         payload=payload
#     )
#     assert parsed.subtotal == payload["quantity"] * parsed.unit_price



@pytest.mark.update_cart_item
async def test_update_cart_another_user(
        auth_client: AsyncClient,
        api_path,
        client: AsyncClient,
        cart_with_one_product: CartModel,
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




#TODO: Изменение количества, превышение остатка, чужой товар