from typing import Any, Literal
from uuid import uuid4

from httpx import AsyncClient
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.testing.pickleable import User
from sqlalchemy.util import await_

from shopapi.core.security import hash_password
from shopapi.models import UserModel
from shopapi.models.enums import UserRole
from shopapi.schemas.auth import AuthResponseSchema, TokenResponseSchema
from tests.utils.parsing import parse_response_schema


def make_random_credentials(
        email: EmailStr | None = None,
        password: str = "!TestPassword123",
):
    if email is None:
        email = f"test-{uuid4().hex[:8]}@example.ru"
    return {
        "email": email,
        "password": password,
    }


async def create_user(
        db_session: AsyncSession,
        password: str = "!TestPassword123",
        role: Literal[UserRole.USER, UserRole.ADMIN] = UserRole.USER,
        email: EmailStr | None = None,
) -> UserModel:
    if email is None:
        email = make_random_credentials()["email"]
    user = UserModel(
        email=email,
        password_hash=hash_password(password),
        role=role,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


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