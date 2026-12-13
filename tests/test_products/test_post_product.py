from datetime import datetime, timezone, timedelta
from decimal import Decimal
from typing import Any, Literal

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CategoryModel
from tests.conftest import db_session

from shopapi.models import ProductModel
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail, parse_response_schema
from tests.helpers.products import post_product_parsed, get_product_parsed
from tests.schemas import StrictProductResponse
from tests.helpers.db import read_db_pkey_or_none


ROUTE_NAME = "admin_post_product"


@pytest.mark.post_product
async def test_post_product_response_contract(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=post_product_payload,
        schema=StrictProductResponse
    )


@pytest.mark.post_product
async def test_post_product_success_db(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    parsed = await post_product_parsed(
        client=admin_client,
        payload=post_product_payload,
        api_path=api_path
    )
    saved_product = await read_db_pkey_or_none(
        session=db_session,
        model=ProductModel,
        primary_key=parsed.id
    )
    assert parsed.id == saved_product.id
    assert parsed.category_id == saved_product.category_id
    assert parsed.name == saved_product.name
    assert parsed.description == saved_product.description
    assert parsed.stock == saved_product.stock
    assert parsed.is_active  == saved_product.is_active
    assert parsed.price == saved_product.price
    assert parsed.created_at == saved_product.created_at

    now = datetime.now(timezone.utc)
    assert now - timedelta(minutes=1) <= parsed.created_at <= now + timedelta(seconds=5)


@pytest.mark.post_product
async def test_post_product_success_payload(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=post_product_payload
    )
    assert parsed.category_id == post_product_payload["category_id"]
    assert parsed.name == post_product_payload["name"]
    assert parsed.description == post_product_payload["description"]
    assert parsed.stock == post_product_payload["stock"]
    assert parsed.is_active == post_product_payload["is_active"]
    assert parsed.price == Decimal(post_product_payload["price"])


@pytest.mark.post_product
async def test_post_product_price_keeps_two_decimals(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=post_product_payload
    )
    assert parsed.price.as_tuple().exponent == -2


@pytest.mark.post_product
async def test_post_product_datetime_is_aware(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=post_product_payload
    )
    assert parsed.created_at.tzinfo is not None


@pytest.mark.post_product
async def test_post_product_success_payload(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=post_product_payload
    )
    saved_product = (await db_session.execute(
        select(ProductModel)
        .where(ProductModel.id == parsed.id)
    )).scalar_one_or_none()
    assert saved_product is not None

    assert parsed.id == saved_product.id
    assert parsed.category_id == post_product_payload["category_id"]
    assert parsed.name == post_product_payload["name"]
    assert parsed.description == post_product_payload["description"]
    assert parsed.stock == post_product_payload["stock"]
    assert parsed.is_active is True
    assert Decimal(parsed.price) == Decimal(post_product_payload["price"])

    now = datetime.now(timezone.utc)
    assert now - timedelta(minutes=1) <= parsed.created_at <= now + timedelta(seconds=5)


""" Test Field name/description (alphanumeric, special-chars) """
@pytest.mark.post_product
@pytest.mark.parametrize(
    "field_name, field_values", [
        pytest.param("name", "123", id="name-str-numeric"),
        pytest.param("name", "Test Product 2026", id="name-alphanumeric"),
        pytest.param("name", "T%$est_Pr@duct !", id="name-special-chars"),

        pytest.param("description", "123", id="description-str-numeric"),
        pytest.param("description", "Test Description Product 2026", id="description-alphanumeric"),
        pytest.param("description", "Test D@!es%cription_Pr@duct !", id="description-special-chars"),
    ]
)
async def test_post_product_name_and_desc_non_alphabetic_chars(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        field_name: Literal["name", "description"],
        field_values: str
):
    payload = {
        **post_product_payload,
        field_name : field_values
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert getattr(parsed, field_name) == field_values


""" Test Field name/description (number chars) """
@pytest.mark.post_product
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
async def test_post_products_name_and_desc_numeric_values(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        field_name: Literal["name", "description"],
        field_value: int | float
):
    payload = {
        **post_product_payload,
        field_name : field_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/description (any type values) """
@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name, field_values",
    [
        pytest.param("name", None, id="name-None-type"),
        pytest.param("name", [], id="name-list-type"),
        pytest.param("name", {}, id="name-dict-type"),
        pytest.param("name", True, id="name-boolean-type"),

        pytest.param("description", [], id="description-list-type"),
        pytest.param("description", {}, id="description-dict-type"),
        pytest.param("description", True, id="description-boolean-type"),
    ]
)
async def test_post_product_string_fields_invalid_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        field_name: Literal["name", "description"],
        field_values: Any,
):
    payload = {
        **post_product_payload,
        field_name: field_values,
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/description (whitespace for sides) """
@pytest.mark.post_product
async def test_post_product_name_and_description_whitespace_sides(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    payload = {
        **post_product_payload,
        "name": " Name ",
        "description": " Description ",
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.name == payload["name"].strip()
    assert parsed.description == payload["description"].strip()


""" Test Field name """
# length
@pytest.mark.post_product
@pytest.mark.parametrize(
    "name_values",
    [
        pytest.param("a" * 199, id="name-under-max-length"),
        pytest.param("a" * 200, id="name-max-length"),
    ]
)
async def test_post_product_name_max_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        name_values: str
):
    payload = {
        **post_product_payload,
        "name": name_values,
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.name == name_values


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_name_exceeds_max_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    payload = {
        **post_product_payload,
        "name": "a" * 201,
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 200 characters",
    )


@pytest.mark.post_product
@pytest.mark.parametrize(
    "name_values",
    [
        pytest.param("a", id="name-min-value"),
        pytest.param("aa", id="name-exceed-min-value"),
    ]
)
async def test_post_product_name_min_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        name_values: Literal["n", "na"]
):
    payload = {
        **post_product_payload,
        "name":name_values,
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.name == name_values


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
       "name_value", [
            pytest.param( "   ", id="name-whitespace-side-value"),
            pytest.param("", id="name-empty-value"),
    ]
)
async def test_post_product_name_whitespace_values(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        name_value,
):
    payload = {
        **post_product_payload,
        "name": name_value,
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character"
    )


""" Test Field description """
# length
@pytest.mark.post_product
@pytest.mark.parametrize(
    "description_value",
    [
        pytest.param("a" * 2999, id="description-under-max-length"),
        pytest.param("a" * 3000, id="description-max-length"),
    ]
)
async def test_post_product_description_max_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        description_value: str
):
    payload = {
        **post_product_payload,
        "description": description_value,
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.description == description_value


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_description_exceeds_max_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    payload = {
        **post_product_payload,
        "description": "a" * 3001,
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 3000 characters",
    )

@pytest.mark.post_product
@pytest.mark.parametrize(
    "description_value",
    [
        pytest.param("a", id="description-min-value"),
        pytest.param("aa", id="description-exceed-min-value"),
    ]
)
async def test_post_product_description_min_length(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        description_value: Literal["a", "aa"],
        api_path
):
    payload = {
        **post_product_payload,
        "description": description_value,
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.description == description_value


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "description_values", [
        "",
        "   ",
        None
    ]
)
async def test_post_product_description_none(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        description_values: str | None
):
    payload = {
        **post_product_payload,
        "description": description_values,
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.description is None


""" Test Field category_id """
@pytest.mark.post_product
async def test_post_product_category_id_success(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        category: CategoryModel,
        db_session: AsyncSession,
):
    payload = {
        **post_product_payload,
        "category_id": category.id
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.category_id == category.id


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(12.3, id="category_id-float-value"),
        pytest.param("123", id="category_id-str-numeric-value"),
        pytest.param("test!@#", id="category_id-str-value"),
        pytest.param(True, id="category_id-bool-value"),
        pytest.param(None, id="category_id-none-value"),
        pytest.param([], id="category_id-dict-value"),
        pytest.param({}, id="category_id-set-value"),
    ]
)
async def test_post_product_category_id_invalid_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        category_id_value: Any,
):
    payload = {
        **post_product_payload,
        "category_id": category_id_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer",
    )

@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param("", id="category_id-empty-value"),
        pytest.param("   ", id="category_id-whitespace-value"),
    ]
)
async def test_post_product_category_id_whitespace_values(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        category_id_value: Any,
):
    payload = {
        **post_product_payload,
        "category_id": category_id_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer",
    )


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_category_id_incorrect_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    payload = {
        **post_product_payload,
        "category_id": 99999
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Category with id={payload["category_id"]} not found"
    )


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value", [
        pytest.param(0, id="category_id-zero-value"),
        pytest.param(-1, id="category_id-negative-value"),
    ]
)
async def test_post_product_category_id_under_min_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        category_id_value: int
):
    payload = {
        **post_product_payload,
        "category_id": category_id_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0",
    )


""" Test Field price """
@pytest.mark.post_product
@pytest.mark.parametrize(
    "price_value", [
        pytest.param("1200.37", id="price-str-float-value"),
        pytest.param(1200.37, id="price-float-value"),
        pytest.param("1200", id="price-str-numeric-value"),
        pytest.param(1200, id="price-int-value"),

    ]
)
async def test_post_product_price_success(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        price_value: str | float | int
):
    payload = {
        **post_product_payload,
        "price": price_value
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.price == Decimal(str(payload["price"]))


@pytest.mark.post_product
async def test_post_product_price_min_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    payload = {
        **post_product_payload,
        "price": 0.1
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.price == Decimal(str(payload["price"]))


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value", [
        pytest.param(0, id="price-zero-value"),
        pytest.param(-1, id="price-negative-value"),
    ]
)
async def test_post_product_price_under_min_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        price_value: int
):
    payload = {
        **post_product_payload,
        "price": price_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0",
    )


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value", [
        pytest.param( "invalid-price",id="price-str-value"),
        pytest.param( "!@#$",id="price-special-chars-value"),
        pytest.param( "  ",id="price-whitespace-value"),
        pytest.param( "",id="price-empty-value"),
    ]
)
async def test_post_product_price_invalid_string_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        price_value: str
):
    payload = {
        **post_product_payload,
        "price": price_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid decimal"
    )


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "price_value", [
        pytest.param(True, id="price-boolean-value"),
        pytest.param(None, id="price-None-value"),
        pytest.param([], id="price-list-value"),
        pytest.param({}, id="price-dict-value"),
    ]
)
async def test_post_product_price_invalid_any_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        price_value: Any
):
    payload = {
        **post_product_payload,
        "price": price_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Decimal input should be an integer, float, string or Decimal object"
    )


""" Test Field stock """
@pytest.mark.post_product
async def test_post_product_stock_success(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    payload = {
        **post_product_payload,
        "stock": 20
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.stock == payload["stock"]


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "stock_value", [
        pytest.param("invalid-price", id="stock-str-value"),
        pytest.param("!@#$", id="stock-special-chars-value"),
        pytest.param("  ", id="stock-whitespace-value"),
        pytest.param("", id="stock-empty-value"),
        pytest.param(12.3, id="stock-float-value"),
        pytest.param("123", id="stock-str-numeric-value"),
        pytest.param(True, id="stock-bool-value"),
        pytest.param(None, id="stock-none-value"),
        pytest.param([], id="stock-dict-value"),
        pytest.param({}, id="stock-set-value"),
    ]
)
async def test_post_product_stock_invalid_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        stock_value: Any
):
    payload = {
        **post_product_payload,
        "stock": stock_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer"
    )


@pytest.mark.post_product
@pytest.mark.parametrize(
    "stock_value", [
        pytest.param(0, id="stock-zero-value"),
        pytest.param(1, id="stock-exceed-min-value"),
    ]
)
async def test_post_product_stock_min_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        stock_value: int,
):
    payload = {
        **post_product_payload,
        "stock": stock_value
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.stock == payload["stock"]


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_stock_under_min_value(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    payload = {
        **post_product_payload,
        "stock": -1
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 0",
    )


""" Test Field is_active """
@pytest.mark.post_product
@pytest.mark.parametrize(
    "is_active_value", [
        pytest.param(True, id="is_active-bool-True-value"),
        pytest.param(False, id="is_active-bool-False-value"),
        pytest.param("True", id="is_active-bool-True-str-value"),
        pytest.param("False", id="is_active-bool-False-str-value"),
    ]
)
async def test_post_product_is_active_success(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        is_active_value: bool | str
):
    payload = {
        **post_product_payload,
        "is_active": is_active_value
    }
    parsed = await post_product_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert str(parsed.is_active) == str(payload["is_active"])


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "is_active_value", [
        pytest.param("invalid-active", id="is_active-str-value"),
        pytest.param("!@#$", id="is_active-special-chars-value"),
        pytest.param("  ", id="is_active-whitespace-value"),
        pytest.param("", id="is_active-empty-value"),
        pytest.param("123", id="is_active-str-numeric-value"),
        pytest.param(123, id="is_active-float-value"),
    ]
)
async def test_post_product_is_active_invalid_to_interpret(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        is_active_value: str | float | int
):
    payload = {
        **post_product_payload,
        "is_active": is_active_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid boolean, unable to interpret input"
    )


@pytest.mark.post_product
@pytest.mark.negative
@pytest.mark.parametrize(
    "is_active_value", [
        pytest.param(12.3, id="is_active-float-value"),
        pytest.param(None, id="is_active-none-value"),
        pytest.param([], id="is_active-dict-value"),
        pytest.param({}, id="is_active-set-value"),
    ]
)
async def test_post_product_is_active_invalid_any_types(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
        is_active_value: Any
):
    payload = {
        **post_product_payload,
        "is_active": is_active_value
    }
    response = await admin_client.post(
        url=api_path(ROUTE_NAME),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid boolean"
    )


""" Authorization Test """
@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_unauthorized(
        client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    response = await client.post(
        url=api_path(ROUTE_NAME),
        json=post_product_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated",
    )


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_invalid_token(
        client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path
):
    response = await client.post(
        url=api_path(ROUTE_NAME),
        headers={
            "Authorization": "invalid-token",
        },
        json=post_product_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.post_product
@pytest.mark.negative
async def test_post_product_user_token(
        auth_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    response = await auth_client.post(
        url=api_path(ROUTE_NAME),
        json=post_product_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )
