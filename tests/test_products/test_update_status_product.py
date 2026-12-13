import re
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.routing import NoMatchFound

from shopapi.models import ProductModel
from shopapi.schemas.product import ProductStatusUpdateResponseSchema
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail, parse_response_schema
from tests.schemas import StrictProductStatusUpdateResponse


ROUTE_NAME = "admin_patch_product_item_status"


@pytest.mark.update_product_status
async def test_update_status_product_response_contract(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "is_active": False,
    }
    response_patch = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
    ),
        json=payload,
    )
    parse_response_schema(
        response=response_patch,
        schema=StrictProductStatusUpdateResponse,
        expected_status_code=200
    )


@pytest.mark.update_product_status
async def test_update_status_product_false(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    assert product.is_active is True
    payload = {
        "is_active": False,
    }
    response_patch = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response_patch,
        schema=ProductStatusUpdateResponseSchema,
        expected_status_code=200
    )
    assert parsed.is_active is False

    response_get = await admin_client.get(
        url=api_path("get_product_item", product_id=product.id),
    )
    result = response_get.json()
    assert result['is_active'] == payload['is_active']


@pytest.mark.update_product_status
async def test_update_status_product_true(
        admin_client: AsyncClient,
        product: ProductModel,
        db_session: AsyncSession,
        api_path,
):
    setattr(product, "is_active", False)
    await db_session.commit()

    assert product.is_active is False

    payload = {
        "is_active": True,
    }
    response_patch = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response_patch,
        schema=ProductStatusUpdateResponseSchema,
        expected_status_code=200
    )
    assert parsed.is_active is True

    response_get = await admin_client.get(
        url=api_path("get_product_item", product_id=product.id),
    )
    result = response_get.json()
    assert result['is_active'] == payload['is_active']


@pytest.mark.update_product_status
@pytest.mark.negative
@pytest.mark.parametrize(
    "is_active_value",
    [
        pytest.param("invalid-active", id="is_active-str-value"),
        pytest.param("!@#$", id="is_active-special-chars-value"),
        pytest.param("  ", id="is_active-whitespace-value"),
        pytest.param("", id="is_active-empty-value"),
        pytest.param("123", id="is_active-str-numeric-value"),
        pytest.param(123, id="is_active-float-value"),
    ]
)
async def test_update_status_product_invalid_payload(
        admin_client: AsyncClient,
        product: ProductModel,
        is_active_value: str | int,
        api_path,
):
    payload = {
        "is_active": is_active_value,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid boolean, unable to interpret input",
    )


@pytest.mark.update_product_status
@pytest.mark.negative
@pytest.mark.parametrize(
    "product_id_value",
    [
        pytest.param(1.5, id="product_id-float-value"),
        pytest.param("test!@#", id="product_id-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="product_id-whitespace-value"),
        pytest.param(True, id="product_id-boolean-value"),
        pytest.param(None, id="product_id-None-value"),
        pytest.param([], id="product_id-list-value"),
        pytest.param({}, id="product_id-dict-value")
    ]
)
async def test_update_status_invalid_types_product_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        product_id_value: Any,
):
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id_value
        ),
        json={
            "is_active": False
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_without_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    msg = 'No route exists for name "admin_patch_product_item_status" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=re.escape(msg)
    ):
        await admin_client.patch(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.update_product_status
@pytest.mark.negative
async def test_update_status_unauthorize(
        client: AsyncClient,
        product: ProductModel,
        api_path,
        db_session: AsyncSession,
):
    setattr(product, "is_active", False)
    await db_session.commit()

    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={
            "is_active": True
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.update_product_status
@pytest.mark.negative
async def test_update_status_invalid_token(
        client: AsyncClient,
        product: ProductModel,
        db_session: AsyncSession,
        api_path,
):
    setattr(product, "is_active", False)
    await db_session.commit()

    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        headers={
            "Authorization": "invalid-token",
        },
        json={
            "is_active": True
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.update_product_status
@pytest.mark.negative
async def test_update_status_with_user_token(
        auth_client: AsyncClient,
        product: ProductModel,
        db_session: AsyncSession,
        api_path,
):
    setattr(product, "is_active", False)
    await db_session.commit()

    response = await auth_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={
            "is_active": True
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )
