from typing import Any, Literal

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from tests.utils.parsing import parse_response_schema, assert_exception_error_detail, assert_validation_error_detail
from tests.schemas import StrictCategoryResponse
from tests.helpers.db import read_db_pkey_or_none



async def _add_category_parsed(
        client: AsyncClient,
        payload: dict[str, Any],
        api_path,
        *,
        schema: type[BaseModel] = CategoryResponseSchema,
        status_code: int = 201,
):
    response = await client.post(
        url=api_path("admin_post_category"),
        json=payload,
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code,
    )
    return parsed


@pytest.mark.post_category
async def test_post_category_response_contract(
        admin_client: AsyncClient,
        api_path,
        post_category_payload: dict[str, Any],
):
    await _add_category_parsed(
        admin_client,
        payload=post_category_payload,
        api_path=api_path,
        schema=StrictCategoryResponse,
    )


@pytest.mark.post_category
async def test_post_category_success_payload(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path
):
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=post_category_payload,
        api_path=api_path
    )
    assert parsed.name == post_category_payload["name"]
    assert parsed.slug == post_category_payload["slug"]


@pytest.mark.post_category
async def test_post_category_success_db(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=post_category_payload,
        api_path=api_path
    )
    saved_category = await read_db_pkey_or_none(
        session=db_session,
        model=CategoryModel,
        primary_key=parsed.id,
    )
    assert saved_category.name == parsed.name
    assert saved_category.slug == parsed.slug


""" Test Field name """
@pytest.mark.post_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "name_value", [
        pytest.param(123, id="name-integer-value"),
        pytest.param(12.3, id="name-float-value"),
        pytest.param(True, id="name-boolean-value"),
        pytest.param(None, id="name-None-value"),
        pytest.param([], id="name-list-value"),
        pytest.param({}, id="name-dict-value"),
    ]
)
async def test_post_category_name_invalid_types(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        name_value: Any,
):
    payload = {
        **post_category_payload,
        "name": name_value,
    }
    response = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string"
    )


@pytest.mark.post_category
@pytest.mark.parametrize(
    "name_value", [
        pytest.param("123", id="name-str-numeric"),
        pytest.param("null", id="name-str-json-none"),
        pytest.param("Test Category 2026", id="name-alphanumeric"),
        pytest.param("T%$est_C@tegor1!", id="name-special-chats"),
    ]
)
async def test_post_category_name_alphabetic_chars(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        name_value: str,
):
    payload = {
        **post_category_payload,
        "name": name_value,
    }
    await _add_category_parsed(
        client=admin_client,
        payload=payload,
        api_path=api_path,
    )


""" Test Field slug """
@pytest.mark.post_category
@pytest.mark.parametrize(
    "slug_value", [
        pytest.param("123", id="slug-str-numeric"),
        pytest.param("null", id="slug-str-json-none"),
        pytest.param("slug2026", id="slug-alphanumeric"),
        pytest.param("test-category-slug", id="slug-special-char"),
    ]
)
async def test_post_category_slug_alphabetic_chars(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        slug_value: str,
):
    payload = {
        **post_category_payload,
        "slug": slug_value,
    }
    await _add_category_parsed(
        client=admin_client,
        payload=payload,
        api_path=api_path,
    )


@pytest.mark.post_category
@pytest.mark.negative
async def test_post_category_slug_special_chars(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
):
    payload = {
        **post_category_payload,
        "slug": "slug!@#$%^&*()_+",
    }
    response = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should match pattern '^[a-z0-9]+(?:-[a-z0-9]+)*$'"
    )


@pytest.mark.post_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "slug_value", [
        pytest.param(12.3, id="slug-int-value"),
        pytest.param(True, id="slug-bool-value"),
        pytest.param(None, id="slug-none-value"),
        pytest.param([], id="slug-dict-value"),
        pytest.param({}, id="slug-set-value"),
    ]
)
async def test_post_category_slug_invalid_types(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        slug_value: Any,
):
    payload = {
        **post_category_payload,
        "slug": slug_value
    }
    response = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/slug same value """
@pytest.mark.post_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_changed, field_const, field_value", [
        pytest.param("slug", "name", "test-category-slug", id="another-slug"),
        pytest.param("name", "slug", "Test Category Name", id="another-name"),
    ]
)
async def test_post_category_name_and_slug_same_value(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        field_changed: Literal["slug", "name"],
        field_const: Literal["name", "slug"],
        field_value: str,
        api_path,
):
    await _add_category_parsed(
        client=admin_client,
        payload=post_category_payload,
        api_path=api_path
    )
    payload_second = {
        **post_category_payload,
        field_changed: field_value,
    }
    response_post_second = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload_second,
    )
    assert_exception_error_detail(
        response=response_post_second,
        expected_status_code=409,
        message_error=f"Category with {field_const}='{post_category_payload[field_const]}' already exists"
    )


""" Test Field name/description (whitespace for sides) """
@pytest.mark.post_category
async def test_post_category_name_and_slug_whitespace_sides(
        admin_client: AsyncClient,
        post_product_payload: dict[str, Any],
        api_path,
):
    payload = {
        "name": " Name ",
        "slug": " slug ",
    }
    parsed = await _add_category_parsed(
        client=admin_client,
        api_path=api_path,
        payload=payload
    )
    assert parsed.name == payload["name"].strip()
    assert parsed.slug == payload["slug"].strip()


""" Test Field name/slug (min length) """
@pytest.mark.post_category
@pytest.mark.post_category
@pytest.mark.parametrize(
    "field_name, field_value", [
        pytest.param("name", "n", id="name-min-length"),
        pytest.param("name", "na", id="name-exceed-min-length"),

        pytest.param("slug", "n", id="slug-min-length"),
        pytest.param("slug", "na", id="slug-exceed-min-length"),
    ]
)
async def test_post_product_name_min_length(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        field_name: Literal["name", "slug"],
        field_value: str,
):
    payload = {
        **post_category_payload,
        field_name: field_value,
    }
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=payload,
        api_path=api_path,
    )
    assert getattr(parsed, field_name) == field_value


""" Test Field name/slug (whitespace/under min length) """
@pytest.mark.post_category
@pytest.mark.negative
@pytest.mark.parametrize(
       "field_name, field_value", [
            pytest.param( "name","   ", id="name-whitespace-value"),
            pytest.param("name","", id="name-empty-value"),

            pytest.param( "slug","   ", id="slug-whitespace-side-value"),
            pytest.param("slug","", id="slug-empty-value"),
    ]
)
async def test_post_category_name_slug_whitespace_values(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        field_name: Literal["name", "slug"],
        field_value: str,
):
    payload = {
        **post_category_payload,
        field_name: field_value,
    }
    response = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character"
    )


""" Test Field name/slug (max length) """
@pytest.mark.post_category
@pytest.mark.parametrize(
    "field_name, field_value", [
        pytest.param("name","n" * 199,id="name-under-max-length"),
        pytest.param("name","n" * 200,id="name-max-length"),

        pytest.param("slug", "s" * 199, id="slug-under-max-length"),
        pytest.param("slug", "s" * 200, id="slug-max-length"),
    ]
)
async def test_post_category_name_slug_max_length(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
        field_value: str,
        field_name: Literal["name", "slug"]
):
    payload = {
        **post_category_payload,
        field_name: field_value,
    }
    parsed = await _add_category_parsed(
        client=admin_client,
        payload=payload,
        api_path=api_path,
    )
    assert getattr(parsed, field_name) == field_value


""" Test Field name/slug (exceeds max length) """
@pytest.mark.post_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name", [
        pytest.param( "name", id="name-exceeds-max-length"),
        pytest.param( "slug", id="slug-exceeds-max-length"),
    ]
)
async def test_post_category_fields_exceeds_max_length(
        admin_client: AsyncClient,
        post_category_payload: dict[str, Any],
        field_name: Literal["name","slug"],
        api_path
):
    payload = {
        **post_category_payload,
        field_name: "s" * 201,
    }
    response = await admin_client.post(
        url=api_path("admin_post_category"),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 200 characters",
    )


""" Authorization Test """
@pytest.mark.post_category
@pytest.mark.negative
async def test_post_category_unauthorized(
        client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
):
    response = await client.post(
        url=api_path("admin_post_category"),
        json=post_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated",
    )


@pytest.mark.post_category
@pytest.mark.negative
async def test_post_category_invalid_token(
        client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path
):
    response = await client.post(
        url=api_path("admin_post_category"),
        headers={
            "Authorization": "invalid-token",
        },
        json=post_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.post_category
@pytest.mark.negative
async def test_post_category_user_token(
        auth_client: AsyncClient,
        post_category_payload: dict[str, Any],
        api_path,
):
    response = await auth_client.post(
        url=api_path("admin_post_category"),
        json=post_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )
