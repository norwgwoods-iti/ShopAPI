import re
from decimal import Decimal
from typing import Any, Literal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.routing import NoMatchFound

from shopapi.models import ProductModel, CategoryModel
from tests.utils.parsing import assert_exception_error_detail, assert_validation_error_detail
from tests.helpers.products import patch_product_and_parse
from tests.schemas import StrictProductResponse
from tests.helpers.db import read_db_pkey_or_none


ROUTE_NAME = "admin_patch_product_item"


@pytest.mark.update_product
async def test_update_product_response_contract(
        admin_client: AsyncClient,
        products: list[ProductModel],
        update_product_payload: dict[str, Any],
        api_path
):
    product = products[0]
    await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        payload=update_product_payload,
        api_path=api_path,
        schema=StrictProductResponse
    )


@pytest.mark.update_product
async def test_update_product_success_db(
        admin_client: AsyncClient,
        products: list[ProductModel],
        update_product_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    product = products[0]

    parsed = await patch_product_and_parse(
        client=admin_client,
        payload=update_product_payload,
        product_id=product.id,
        api_path=api_path,
    )
    saved_update_product = await read_db_pkey_or_none(
        session=db_session,
        model=ProductModel,
        primary_key=product.id,
    )
    assert saved_update_product.id == parsed.id
    assert saved_update_product.category_id == parsed.category_id
    assert saved_update_product.name == parsed.name
    assert saved_update_product.description == parsed.description
    assert saved_update_product.stock == parsed.stock
    assert saved_update_product.is_active == parsed.is_active
    assert saved_update_product.price == parsed.price
    assert saved_update_product.created_at == parsed.created_at


@pytest.mark.update_product
async def test_update_product_success_payload(
        admin_client: AsyncClient,
        products: list[ProductModel],
        update_product_payload: dict[str, Any],
        api_path
):
    product = products[0]
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        payload=update_product_payload,
        api_path=api_path
    )
    assert parsed.id == product.id
    assert parsed.category_id == update_product_payload["category_id"]
    assert parsed.name == update_product_payload["name"]
    assert parsed.description == update_product_payload["description"]
    assert parsed.price == Decimal(str(update_product_payload["price"]))
    assert parsed.stock == update_product_payload["stock"]
    assert parsed.is_active == product.is_active
    assert parsed.created_at == product.created_at


@pytest.mark.update_product
async def test_update_product_price_keeps_two_decimals(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload={
            "name": "Test Update Product",
        },
    )
    assert parsed.price.as_tuple().exponent == -2


@pytest.mark.update_product
async def test_update_product_datetime_is_aware(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload={
            "name": "Test Update Product",
        },
    )
    assert parsed.created_at.tzinfo is not None


@pytest.mark.update_product
@pytest.mark.parametrize(
    "payload_field, payload_value",
    [
        pytest.param("name", "Test Update Product", id="name-value"),
        pytest.param("description", "Test Update Product", id="description-value"),
        pytest.param("category_id", 2, id="category_id-value"),
        pytest.param("price","900.10", id="price-value"),
        pytest.param("stock", 27, id="stock-value"),
    ]
)
async def test_update_field(
        admin_client,
        products: list[ProductModel],
        payload_field: Literal["name", "description", "category_id", "price", "stock"],
        payload_value: str | int | float,
        api_path
):
    product = products[0]
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload={
            payload_field: payload_value
        },
    )
    if payload_field == "price":
        assert parsed.price == Decimal(str(payload_value))
    else:
        assert getattr(parsed, payload_field) == payload_value


@pytest.mark.update_product
@pytest.mark.negative
async def test_update_product_incorrect_id(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    product_id = 9999999
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product_id
        ),
        json={
            "name": "Test Update Product",
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Product with id='{product_id}' not found"
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_update_product_empty_data(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={}
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=400,
        message_error="No fields provided for update"
    )


""" Test Field name/description (alphanumeric, special-chars) """
#validate
@pytest.mark.update_product
@pytest.mark.parametrize(
    "field_name, field_value",
        [
        pytest.param("name", "Test Product 2026", id="name-alphanumeric"),
        pytest.param("name", "T%$est_Pr@duct !", id="name-special-chars"),
        pytest.param("description", "Description Product 2026", id="description-alphanumeric"),
        pytest.param("description", "D@!es%cription_Pr@duct !", id="description-special-chars"),
    ]
)
async def test_patch_products_name_and_desc_non_alphabetic_chars(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        field_name: Literal["name", "description"],
        field_value: str
):
    payload = {
        field_name: field_value
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert getattr(parsed, field_name) == field_value


""" Test Field name/description (number chars) """
@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name, field_value",
    [
        pytest.param("name", 123, id="name-integer-value"),
        pytest.param("name", 12.3, id="name-float-value"),
        pytest.param("description", 123, id="description-integer-value"),
        pytest.param("description", 12.3, id="description-float-value"),
    ]
)
async def test_patch_products_name_and_desc_numeric_values(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        field_name: Literal["name", "description"],
        field_value: int | float
):
    payload = {
        field_name: field_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/description (any type values) """
@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name, field_value",
    [
        pytest.param("name", [], id="name-list-type"),
        pytest.param("name", {}, id="name-dict-type"),
        pytest.param("name", True, id="name-boolean-type"),

        pytest.param("description", [], id="description-list-type"),
        pytest.param("description", {}, id="description-dict-type"),
        pytest.param("description", True, id="description-boolean-type"),
    ]
)
async def test_patch_product_string_fields_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        field_name: Literal["name", "description"],
        field_value: Any,
):
    payload = {
        field_name: field_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/category_id/price/stock (None value) """
@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name",
    [
        pytest.param("name", id="name-field"),
        pytest.param("category_id", id="category_id-field"),
        pytest.param("price", id="price-field"),
        pytest.param("stock", id="stock-field"),
    ]
)
async def test_patch_product_none_value_fields(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        field_name: Literal["name", "category_id", "price", "stock"],
):
    payload = {
        field_name: None,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error=f'Value error, "{field_name}" cannot be null',
    )


""" Test Field name/description (whitespace for sides) """
@pytest.mark.update_product
@pytest.mark.parametrize(
    "field_name",
    [
        pytest.param("name", id="name-field"),
        pytest.param("description", id="description-field"),
    ]
)
async def test_patch_product_name_and_description_whitespace_sides(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        field_name: Literal["name", "description"],
):
    payload = {
        field_name: " Whitespaces ",
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert getattr(parsed, field_name) == payload[field_name].strip()


""" Test Field name """
# length
@pytest.mark.update_product
@pytest.mark.parametrize(
    "name_values", [
        pytest.param("a" * 199, id="name-under-max-value"),
        pytest.param("a" * 200, id="name-max-value"),
    ]
)
async def test_patch_product_name_max_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        name_values: str
):
    payload = {
        "name": name_values,
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.name == name_values


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_name_exceeds_max_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "name": "s" * 201,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 200 characters",
    )


@pytest.mark.update_product
@pytest.mark.parametrize(
    "name_value",
    [
        pytest.param("a", id="name-min-length"),
        pytest.param("aa", id="name-exceed-min-length"),
    ]

)
async def test_patch_product_name_min_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        name_value: str
):
    payload = {
        "name": name_value,
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.name == name_value


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_name_under_min_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "name": "",
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character",
    )


# whitespaces
@pytest.mark.update_product
async def test_patch_product_name_whitespace_sides(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    payload = {
        "name": " Whitespaces ",
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.name == payload["name"].strip()


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_name_whitespace_only(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path
):
    payload = {
        "name": "  ",
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character",
    )


""" Test Field description """
# length
@pytest.mark.update_product
@pytest.mark.parametrize(
    "description_value",
    [
        pytest.param("a" * 2999, id="description-under-max-length"),
        pytest.param("a" * 3000, id="description-max-length"),
    ]
)
async def test_patch_product_description_max_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        description_value: str,
):
    payload = {
        "description": description_value,
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.description == description_value


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_description_exceeds_max_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "description": "d" * 3001,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 3000 characters",
    )


@pytest.mark.update_product
async def test_patch_product_description_min_length(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "description": "a",
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.description == payload["description"]


@pytest.mark.update_product
@pytest.mark.parametrize(
    "description_value", [
        pytest.param("", id="description-str-empty-value"),
        pytest.param("   ", id="description-whitespace-value"),
        pytest.param(None, id="description-none-value"),
    ]
)
async def test_patch_product_description_none(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        description_value: str | None,
):
    payload = {
        "description": description_value,
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.description is None


""" Test Field category_id """
@pytest.mark.update_product
async def test_patch_product_category_id_success(
        admin_client: AsyncClient,
        products: list[ProductModel],
        category: CategoryModel,
        api_path,
):
    payload = {
        "category_id": products[1].category_id
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=products[0].id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.category_id == products[1].category_id


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(12.3, id="category_id-float-value"),
        pytest.param("123", id="category_id-str-numeric-value"),
        pytest.param("!@#$", id="category_id-str-value"),
        pytest.param("", id="category_id-str-empty-value"),
        pytest.param("   ", id="category_id-whitespace-value"),
        pytest.param(True, id="category_id-bool-value"),
        pytest.param([], id="category_id-dict-value"),
        pytest.param({}, id="category_id-set-value"),

    ]
)
async def test_patch_product_category_id_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        category_id_value: Any,
):
    payload = {
        "category_id": category_id_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer",
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_category_id_none(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "category_id": None
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error='Value error, "category_id" cannot be null',
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_category_id_incorrect_value(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "category_id": 99999
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f'Category with id={payload["category_id"]} not found'
    )


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(0, id="category_id-zero-value"),
        pytest.param(-1, id="category_id-negative-value"),
    ]
)
async def test_patch_product_category_id_under_min_value(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        category_id_value: int,
):
    payload = {
        "category_id": category_id_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0",
    )


""" Test Field price """
@pytest.mark.update_product
@pytest.mark.parametrize(
    "price_value",
    [
        pytest.param("1200.37", id="price-str-float-value"),
        pytest.param(1200.37, id="price-float-value"),
        pytest.param("1200", id="price-str-numeric-value"),
        pytest.param("1", id="price-str-int-min"),
        pytest.param("0.01", id="price-str-decimal-min"),
    ]
)
async def test_patch_product_price_success(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        price_value: str | float | Decimal,
):
    payload = {
        "price": price_value
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.price == Decimal(str(payload["price"]))


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value",
    [
        pytest.param(0, id="price-zero-value"),
        pytest.param(-1, id="price-negative-value"),
    ]
)
async def test_patch_product_price_under_min_value(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        price_value: int,
):
    payload = {
        "price": price_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0",
    )


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value",
    [
        pytest.param("invalid-price", id="price-invalid-value"),
        pytest.param("!@#$$", id="price-special-chars-value"),
        pytest.param("  ", id="price-whitespace-value"),
        pytest.param("", id="price-str-empty-value"),
    ]
)
async def test_patch_product_price_invalid_string_types(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        price_value: str,
):
    payload = {
        "price": price_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid decimal"
    )


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value",
    [
        pytest.param([], id="price-list-value"),
        pytest.param({}, id="price-dict-value"),
        pytest.param(True, id="price-bool-value"),
    ]
)
async def test_patch_product_price_invalid_any_types(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        price_value: Any,
):
    payload = {
        "price": price_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Decimal input should be an integer, float, string or Decimal object"
    )


""" Test Field stock """
@pytest.mark.update_product
async def test_patch_product_stock_success(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "stock": 20
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.stock == payload["stock"]


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "stock_value",
    [
        pytest.param("invalid-stock", id="stock-invalid-value"),
        pytest.param("!@#$$", id="stock-str-value"),
        pytest.param("   ", id="stock-whitespace-value"),
        pytest.param("", id="stock-str-empty-value"),
        pytest.param("123", id="stock-str-numeric-value"),
        pytest.param(12.3, id="stock-float-value"),
        pytest.param([], id="stock-dict-value"),
        pytest.param({}, id="stock-set-value"),
        pytest.param(True, id="stock-bool-value"),
    ]
)
async def test_patch_product_stock_invalid_types(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        stock_value: Any,
):
    payload = {
        "stock": stock_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer"
    )


@pytest.mark.update_product
@pytest.mark.parametrize(
    "stock_value",
    [
        pytest.param(0, id="stock-min-value"),
        pytest.param(1, id="stock-exceed-min-value"),
    ]
)
async def test_patch_product_stock_min_value(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
        stock_value: int,
):
    payload = {
        "stock": stock_value
    }
    parsed = await patch_product_and_parse(
        client=admin_client,
        product_id=product.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.stock == payload["stock"]


@pytest.mark.update_product
@pytest.mark.negative
async def test_patch_product_stock_under_min_value(
        admin_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    payload = {
        "stock": -1
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 0",
    )


@pytest.mark.update_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "product_id_value",
    [
        pytest.param(1.5, id="product_id-float-value"),
        pytest.param("!@#$", id="product_id-str-alphabet-and-symbols-value"),
        pytest.param("   ", id="product_id-whitespace-value"),
        pytest.param(True, id="product_id-boolean-value"),
        pytest.param(None, id="product_id-None-value"),
        pytest.param([], id="product_id-list-value"),
        pytest.param({}, id="product_id-dict-value")
    ]
)
async def test_update_product_invalid_types_product_id(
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
            "name": "Test Update Product",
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
    msg = 'No route exists for name "admin_patch_product_item" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=re.escape(msg)
    ):
        await admin_client.patch(
            url=api_path(ROUTE_NAME)
        )


""" Authorization Test """
@pytest.mark.update_product
@pytest.mark.negative
async def test_update_product_unauthorized(
        client: AsyncClient,
        product: ProductModel,
        api_path,
):
    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={
            "name": "Test Update Product",
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_update_product_invalid_token(
        client: AsyncClient,
        product: ProductModel,
        api_path,
):
    product = product

    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={
            "name": "Test Update Product",
        },
        headers={
            "Authorization": "invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.update_product
@pytest.mark.negative
async def test_update_product_user_token(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path,
):
    product = product

    response = await auth_client.patch(
        url=api_path(
            ROUTE_NAME,
            product_id=product.id
        ),
        json={
            "name": "Test Update Product",
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )