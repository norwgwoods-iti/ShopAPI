from typing import Any

from httpx import AsyncClient
from pydantic import BaseModel

from shopapi.schemas.cart import CartListResponseSchema
from tests.utils.parsing import parse_response_schema


async def get_cart_parsed(
        client: AsyncClient,
        api_path,
        *,
        schema: type[BaseModel] = CartListResponseSchema,
        status_code: int = 200
):
    response = await client.get(
        url=(api_path("get_cart"))
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
    return parsed


async def add_product_to_cart_parsed(
        client: AsyncClient,
        payload: dict[str, Any],
        api_path,
        *,
        schema: type[BaseModel] = CartListResponseSchema,
        status_code: int = 201
):
    response = await client.post(
        url=api_path("post_cart_item"),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code,
    )
    return parsed