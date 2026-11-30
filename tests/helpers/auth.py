from typing import Any
from uuid import uuid4

from httpx import AsyncClient
from pydantic import BaseModel

from shopapi.schemas.auth import AuthResponseSchema, TokenResponseSchema
from tests.utils.parsing import parse_response_schema


def make_random_credentials():
    return {
        "email": f"test-{uuid4().hex[:8]}@example.ru",
        "password": "!TestPassword123",
    }


async def register_user_parsed(
        client: AsyncClient,
        api_path,
        *,
        schema: type[BaseModel] = AuthResponseSchema,
        payload: dict [str, Any],
):
    response_register = await client.post(
        url=api_path("register"),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response_register,
        schema=schema,
        expected_status_code=201
    )
    assert parsed.email == payload["email"]
    assert parsed.role == "user"

    return parsed


async def register_login_user_parsed(
        client: AsyncClient,
        api_path,
        *,
        schema: type[BaseModel] = TokenResponseSchema,
        payload: dict [str, Any],
):
    await register_user_parsed(
        client=client,
        api_path=api_path,
        payload=payload,
    )
    response_login = await client.post(
        url=api_path("login"),
        data={
            "username": payload["email"],
            "password": payload["password"],
        }
    )
    parsed = parse_response_schema(
        response=response_login,
        schema=schema,
        expected_status_code=200
    )
    client.headers["Authorization"] = f"Bearer {parsed.access_token}"
    return parsed