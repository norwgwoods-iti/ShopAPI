import re
from typing import Any, Literal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.routing import NoMatchFound

from shopapi.models import  CategoryModel
from tests.utils.parsing import assert_exception_error_detail, assert_validation_error_detail
from tests.helpers.categories import patch_category_parsed
from tests.schemas import StrictCategoryResponse
from tests.helpers.db import read_db_pkey_or_none


ROUTE_NAME = "admin_patch_category"


@pytest.mark.patch_category
async def test_update_category_response_contract(
        admin_client: AsyncClient,
        list_categories: list[CategoryModel],
        update_category_payload: dict[str, Any],
        api_path
):
    category = list_categories[0]
    await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=update_category_payload,
        api_path=api_path,
        schema=StrictCategoryResponse,
    )


@pytest.mark.patch_category
async def test_update_category_success_db(
        admin_client: AsyncClient,
        list_categories: list[CategoryModel],
        update_category_payload: dict[str, Any],
        db_session: AsyncSession,
        api_path
):
    category = list_categories[0]
    parsed = await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=update_category_payload,
        api_path=api_path,
    )
    saved_update_category = await read_db_pkey_or_none(
        session=db_session,
        model=CategoryModel,
        primary_key=category.id,
    )
    assert saved_update_category.id == parsed.id
    assert saved_update_category.name == parsed.name
    assert saved_update_category.slug == parsed.slug


@pytest.mark.patch_category
async def test_update_category_success_payload(
        admin_client: AsyncClient,
        list_categories: list[CategoryModel],
        update_category_payload: dict[str, Any],
        api_path,
):
    category = list_categories[0]
    parsed = await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=update_category_payload,
        api_path=api_path,
    )
    assert parsed.id == category.id
    assert parsed.name == update_category_payload["name"]
    assert parsed.slug == update_category_payload["slug"]


""" Test Category ID """
@pytest.mark.patch_category
@pytest.mark.negative
async def test_update_category_incorrect_id(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path
):
    category_id = 9999999
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id
        ),
        json=update_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=404,
        message_error=f"Category with id='{category_id}' not found"
    )


@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(0,id="category_id-int-zero-value"),
        pytest.param(-1,id="category_id-int--negative-value"),
    ]
)
async def test_patch_category_id_under_min_value(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        category_id_value: int,
):
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id_value,
        ),
        json=update_category_payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 1",
    )



@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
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
async def test_patch_category_id_invalid_types(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        category_id_value: Any,
):
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category_id_value
        ),
        json=update_category_payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer"
    )


@pytest.mark.patch_category
@pytest.mark.negative
async def test_patch_category_without_id(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
):
    msg = 'No route exists for name "admin_patch_category" and params "".'
    with pytest.raises(
        NoMatchFound,
        match=re.escape(msg)
    ):
        await admin_client.patch(
            url=api_path(ROUTE_NAME),
            json=update_category_payload
        )


""" Test Field name """
@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "name_value",
    [
        pytest.param(123, id="name-integer-value"),
        pytest.param(12.3, id="name-float-value"),
        pytest.param(True, id="name-boolean-value"),
        pytest.param([], id="name-list-value"),
        pytest.param({}, id="name-dict-value"),
    ]
)
async def test_patch_category_name_invalid_types(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        name_value: Any,
):
    payload = {
        **update_category_payload,
        "name": name_value,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string"
    )


@pytest.mark.patch_category
@pytest.mark.negative
async def test_update_category_empty_data(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path
):
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json={}
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=400,
        message_error="No fields provided for update"
    )


@pytest.mark.patch_category
@pytest.mark.parametrize(
    "name_value",
    [
        pytest.param("123", id="name-str-numeric"),
        pytest.param("null", id="name-str-json-none"),
        pytest.param("Test Category 2026", id="name-alphanumeric"),
        pytest.param("T%$est_C@tegor1!", id="name-special-chats"),
    ]
)
async def test_patch_category_name_non_alphabetic_chars(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        name_value: str,
):
    payload = {
        **update_category_payload,
        "name": name_value,
    }
    await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=payload,
        api_path=api_path,
    )


""" Test Field slug """
@pytest.mark.patch_category
@pytest.mark.parametrize(
    "slug_value",
    [
        pytest.param("123", id="slug-str-numeric"),
        pytest.param("null", id="slug-str-json-none"),
        pytest.param("slug2026", id="slug-alphanumeric"),
        pytest.param("test-category-slug", id="slug-special-char"),
    ]
)
async def test_patch_category_slug_alphabetic_chars(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        slug_value: str,
):
    payload = {
        **update_category_payload,
        "slug": slug_value,
    }
    await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=payload,
        api_path=api_path,
    )


@pytest.mark.patch_category
@pytest.mark.negative
async def test_patch_category_slug_special_chars(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
):
    payload = {
        **update_category_payload,
        "slug": "slug!@#$%^&*()_+",
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should match pattern '^[a-z0-9]+(?:-[a-z0-9]+)*$'"
    )


@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "slug_value",
    [
        pytest.param(12.3, id="slug-int-value"),
        pytest.param(True, id="slug-bool-value"),
        pytest.param([], id="slug-dict-value"),
        pytest.param({}, id="slug-set-value"),
    ]
)
async def test_patch_category_slug_invalid_types(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
        slug_value: Any,
):
    payload = {
        **update_category_payload,
        "slug": slug_value
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid string",
    )


""" Test Field name/slug (None value) """
@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name",
    [
        pytest.param("name", id="name-None"),
        pytest.param("slug", id="slug-None"),
    ]
)
async def test_patch_category_none_value_fields(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
        field_name: Literal["name", "slug"],
):
    payload = {
        field_name: None,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error=f'Value error, "{field_name}" cannot be null',
    )


""" Test Field name/slug (whitespace for sides) """
@pytest.mark.patch_category
async def test_patch_category_name_and_slug_whitespace_sides(
        admin_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    payload = {
        "name": " Name ",
        "slug": " slug ",
    }
    parsed = await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        api_path=api_path,
        payload=payload,
    )
    assert parsed.name == payload["name"].strip()
    assert parsed.slug == payload["slug"].strip()


""" Test Field name/slug (max length) """
@pytest.mark.patch_category
@pytest.mark.patch_category
@pytest.mark.parametrize(
    "field_name, field_value",
    [
        pytest.param("name", "a" * 199, id="name-max-length"),
        pytest.param("name", "a" * 200, id="name-max-length"),

        pytest.param("slug", "a" * 199, id="slug-max-length"),
        pytest.param("slug", "a" * 200, id="slug-max-length"),
    ]
)
async def test_patch_category_name_max_length(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        field_name: Literal["name", "slug"],
        field_value: str,
        api_path,
):
    payload = {
        **update_category_payload,
        field_name: field_value,
    }
    parsed = await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        api_path=api_path,
        payload=payload,
    )
    assert getattr(parsed, field_name) == field_value


""" Test Field name/slug (exceeds max length) """
@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
    "field_name",
    [
        pytest.param( "name", id="name-exceeds-max-length"),
        pytest.param( "slug", id="slug-exceeds-max-length"),
    ]
)
async def test_patch_category_fields_exceeds_max_length(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        field_name: Literal["name","slug"],
        api_path
):
    payload = {
        **update_category_payload,
        field_name: "a" * 201,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=payload
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 200 characters",
    )


""" Test Field name/slug (min length) """
@pytest.mark.patch_category
@pytest.mark.parametrize(
    "field_name, field_value",
    [
        pytest.param("name", "a", id="name-min-length"),
        pytest.param("name", "aa", id="name-exceed-min-length"),

        pytest.param("slug", "a", id="slug-min-length"),
        pytest.param("slug", "aa", id="slug-exceed-min-length"),
    ]
)
async def test_patch_category_name_min_length(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        field_name: Literal["name", "slug"],
        field_value: str,
        api_path,
):
    payload = {
        **update_category_payload,
        field_name: field_value,
    }
    parsed = await patch_category_parsed(
        client=admin_client,
        category_id=category.id,
        payload=payload,
        api_path=api_path,
    )
    assert getattr(parsed, field_name) == field_value


""" Test Field name/slug (whitespace/under min length) """
@pytest.mark.patch_category
@pytest.mark.negative
@pytest.mark.parametrize(
       "field_name, field_value",
    [
        pytest.param( "name","   ", id="name-whitespace-value"),
        pytest.param("name","", id="name-empty-value"),

        pytest.param( "slug","   ", id="slug-whitespace-side-value"),
        pytest.param("slug","", id="slug-empty-value"),
    ]
)
async def test_patch_category_name_slug_whitespace_values(
        admin_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        field_name: Literal["name", "slug"],
        field_value: str,
        api_path,
):
    payload = {
        **update_category_payload,
        field_name: field_value,
    }
    response = await admin_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id,
        ),
        json=payload,
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character"
    )


""" Authorization Test """
@pytest.mark.patch_category
@pytest.mark.negative
async def test_patch_category_unauthorized(
        client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
):
    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=update_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.patch_category
@pytest.mark.negative
async def test_patch_category_invalid_token(
        client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
):
    response = await client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=update_category_payload,
        headers={
            "Authorization": "invalid-token"
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.patch_category
@pytest.mark.negative
async def test_patch_category_user_token(
        auth_client: AsyncClient,
        category: CategoryModel,
        update_category_payload: dict[str, Any],
        api_path,
):
    response = await auth_client.patch(
        url=api_path(
            ROUTE_NAME,
            category_id=category.id
        ),
        json=update_category_payload
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=403,
        message_error="Admin access required"
    )