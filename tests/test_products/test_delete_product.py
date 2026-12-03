from typing import Any
import pytest
from httpx import AsyncClient

from shopapi.models import ProductModel
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail


@pytest.mark.delete_product
async def test_delete_product_success(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response_delete = await admin_client.delete(
        url=api_path("delete_product", product_id=product.id)
    )
    assert response_delete.status_code == 204, response_delete.text
    assert not response_delete.content, response_delete.content

    response_get = await admin_client.get(
        url=api_path("delete_product", product_id=product.id)
    )
    assert response_get.status_code == 404

    assert_exception_error_detail(
        response=response_get,
        expected_status_code=404,
        message_error=f"Product with id='{product.id}' not found"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_incorrect_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    product_id = 999999
    response = await admin_client.delete(
        url=api_path("delete_product", product_id=product_id)
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Product with id='{product_id}' not found",
    )


@pytest.mark.delete_product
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
async def test_delete_product_id_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        product_id: Any,
        api_path,
):
    response = await admin_client.delete(
        url=api_path("delete_product", product_id=product_id)
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


""" Authorization Check """
@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_unauthorized(
        client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await client.delete(
        url=api_path("delete_product", product_id=product.id)
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_invalid_token(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await admin_client.delete(
        url=api_path("delete_product", product_id=product.id),
        headers={
            "Authorization": "invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.delete_product
@pytest.mark.negative
async def test_delete_product_user_token(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await auth_client.delete(
        url=api_path("delete_product", product_id=product.id),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )