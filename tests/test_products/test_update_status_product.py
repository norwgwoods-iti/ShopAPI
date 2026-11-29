from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import ProductModel
from shopapi.schemas.product import ProductStatusUpdateResponseSchema
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail, parse_response_schema
from tests.schemas import StrictProductStatusUpdateResponse


@pytest.mark.update_product_status
async def test_update_status_product_response_contract(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    payload = {
        "is_active": False,
    }
    response_patch = await admin_client.patch(
        url=api_path("patch_product_item_status", product_id=product.id),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response_patch,
        schema=StrictProductStatusUpdateResponse,
        expected_status_code=200
    )


@pytest.mark.update_product_status
async def test_update_status_product_false(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    assert product.is_active is True
    payload = {
        "is_active": False,
    }
    response_patch = await admin_client.patch(
        url=api_path("patch_product_item_status", product_id=product.id),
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
        url=api_path("patch_product_item_status", product_id=product.id),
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
    "check_values", [
        " ", "abcd", 123, "@#$%!"
    ]
)
async def test_update_status_product_invalid_payload(
        admin_client: AsyncClient,
        product: ProductModel,
        check_values: str | int,
        api_path
):
    payload = {
        "is_active": check_values,
    }
    response = await admin_client.patch(
        url=api_path("patch_product_item_status", product_id=product.id),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid boolean, unable to interpret input",
    )


@pytest.mark.update_product_status
@pytest.mark.negative
async def test_update_status_product_no_body(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    response = await admin_client.patch(
        url=api_path("patch_product_item_status", product_id=product.id),
        json={},
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Field required",
    )


@pytest.mark.update_product_status
@pytest.mark.negative
@pytest.mark.parametrize(
    "product_id", [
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
        product_id: Any
):
    response = await admin_client.patch(
        url=api_path("patch_product_item_status", product_id=product_id),
        json={
            "is_active": False
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


""" Authorization Check """
@pytest.mark.update_product_status
@pytest.mark.negative
async def test_update_status_unauthorize(
        client: AsyncClient,
        product: ProductModel,
        api_path,
        db_session: AsyncSession
):
    setattr(product, "is_active", False)
    await db_session.commit()

    response = await client.patch(
        url=api_path("patch_product_item_status", product_id=product.id),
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
        url=api_path("patch_product_item_status", product_id=product.id),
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
        url=api_path("patch_product_item_status", product_id=product.id),
        json={
            "is_active": True
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )
