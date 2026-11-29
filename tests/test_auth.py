from typing import Any
from uuid import uuid4

import pytest
import jwt
from httpx import AsyncClient

from datetime import datetime, timedelta, timezone

from shopapi.core.config import settings
from shopapi.schemas.auth import AuthResponseSchema
from tests.utils.parsing import assert_exception_error_detail, parse_response_schema, assert_validation_error_detail


async def _parsed_user_register_success(
        client: AsyncClient,
        api_path,
        payload: dict [str, Any],
):
    response = await client.post(
        url=api_path("register"),
        json=payload,
    )
    parsed = parse_response_schema(
        response = response,
        schema = AuthResponseSchema,
        expected_status_code = 201
    )
    assert parsed.email == payload["email"]

    assert "password_hash" not in parsed
    assert "created_at" not in parsed

    return parsed


@pytest.mark.auth
async def test_register_user_success(
        client: AsyncClient,
        api_path,
        user_credentials,
):
    await _parsed_user_register_success(
        client=client,
        api_path=api_path,
        payload=user_credentials
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_register_duplicate_email(
        client: AsyncClient,
        api_path,
        user_credentials: dict [str, Any],
):
    await _parsed_user_register_success(
        client=client,
        api_path=api_path,
        payload=user_credentials
    )
    second_response_same_email = await client.post(
        url=api_path("register"),
        json=user_credentials,
    )
    assert_exception_error_detail(
        response=second_response_same_email,
        expected_status_code=400,
        message_error="Email already registered",
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_register_invalid_email(
        client: AsyncClient,
        user_credentials: dict [str, Any],
        api_path,
):
    payload = {
        **user_credentials,
        "email": "not-email",
    }
    response = await client.post(
        url=api_path("register"),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="value is not a valid email address: An email address must have an @-sign."
    )


@pytest.mark.auth
async def test_authenticate_user_success(
        client: AsyncClient,
        api_path,
        user_credentials: dict [str, Any],
):
    parsed_user_register = await _parsed_user_register_success(
        client=client,
        api_path=api_path,
        payload=user_credentials
    )
    response_login = await client.post(
        url=api_path("login"),
        data={
            "username": user_credentials["email"],
            "password": user_credentials["password"],
        }
    )
    assert response_login.headers["Content-Type"].startswith("application/json")
    assert response_login.status_code == 200

    data_login = response_login.json()

    assert "access_token" in data_login
    assert data_login["token_type"] == "bearer"


@pytest.mark.auth
@pytest.mark.negative
async def test_authenticate_user_invalid_password(
        client: AsyncClient,
        api_path,
        user_credentials: dict [str, Any],
):
    parsed_user_register = await _parsed_user_register_success(
        client=client,
        api_path=api_path,
        payload=user_credentials
    )
    response_login = await client.post(
        url=api_path("login"),
        data={
            "username": user_credentials["email"],
            "password": "invalid-password",
        }
    )
    assert_exception_error_detail(
        response=response_login,
        expected_status_code=401,
        message_error="Incorrect username or password"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_register_user_empty_password(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    payload = {
        **user_credentials,
        "password": ""
    }
    response = await client.post(
        url=api_path("register"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Password cannot be empty"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_register_user_non_special_symbol_password(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    payload = {
        **user_credentials,
        "password": "TestPassword123"
    }
    response = await client.post(
        url=api_path("register"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Password must contain at least one special character"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_register_user_non_capital_letter_password(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    payload = {
        **user_credentials,
        "password": "!testpassword123"
    }
    response = await client.post(
        url=api_path("register"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Password must contain at least one uppercase letter"
    )


@pytest.mark.auth
async def test_auth_me_success(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    await _parsed_user_register_success(
        client=client,
        api_path=api_path,
        payload=user_credentials
    )
    response_login = await client.post(
        url=api_path("login"),
        data={
            "username": user_credentials["email"],
            "password": user_credentials["password"],
        }
    )
    access_token = response_login.json()["access_token"]

    response = await client.get(
        url=api_path("me"),
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("application/json")

    result = response.json()

    assert result["email"] == user_credentials["email"]
    assert "id" in result
    assert "role" in result
    assert "password_hash" not in result


@pytest.mark.auth
@pytest.mark.negative
async def test_auth_me_no_token(
        client: AsyncClient,
        api_path
):
    response = await client.get(
        url=api_path("me"),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_auth_me_invalid_token(
        client: AsyncClient,
        api_path
):
    response = await client.get(
        url=api_path("me"),
        headers={
            "Authorization": f"Bearer invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Could not validate token"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_auth_me_expired_token(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    expired_payload = {
        "sub": user_credentials["email"],
        "exp": datetime.now(timezone.utc) - timedelta(minutes=10)
    }
    access_token = jwt.encode(
        expired_payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    response = await client.get(
        url=api_path("me"),
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Could not validate token"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_auth_me_no_email_token(
        client: AsyncClient,
        api_path,
):
    payload = {
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10)
    }
    access_token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    response = await client.get(
        url=api_path("me"),
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Could not validate token"
    )


@pytest.mark.auth
@pytest.mark.negative
async def test_auth_me_unknown_user_token(
        client: AsyncClient,
        api_path,
        user_credentials: dict[str, Any],
):
    payload = {
        "sub": user_credentials["email"],
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10)
    }
    access_token = jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    response = await client.get(
        url=api_path("me"),
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Could not validate token"
    )


