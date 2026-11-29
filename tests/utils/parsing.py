from decimal import Decimal
from typing import Any

import httpx
from httpx import AsyncClient
from pydantic import BaseModel

from shopapi.schemas.product import ProductResponseSchema


def parse_response_schema(
        *,
        response: httpx.Response,
        schema: type[BaseModel],
        expected_status_code: int
):
    assert response.status_code == expected_status_code, response.text
    assert response.headers["Content-Type"].startswith("application/json")

    payload = response.json()

    parsed = schema.model_validate(payload)

    return parsed


def assert_exception_error_detail(
        response: httpx.Response,
        expected_status_code: int,
        message_error: str,
) -> None:
    assert response.status_code == expected_status_code, response.text
    assert response.headers["Content-Type"].startswith("application/json")

    payload = response.json()
    assert payload["error"] is True
    assert payload["status_code"] == response.status_code

    assert "detail" in payload
    assert payload["detail"] in ({"message": message_error}, message_error)


def assert_validation_error_detail(
        *,
        response: httpx.Response,
        expected_status_code: int,
        message_error: str | dict[str, Any],
) -> None:
    assert response.status_code == expected_status_code, response.text
    assert response.headers["Content-Type"].startswith("application/json")

    payload = response.json()
    assert "detail" in payload

    detail = payload["detail"][0]
    assert detail["msg"] == message_error



