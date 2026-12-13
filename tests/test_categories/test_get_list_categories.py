from typing import Literal, Any

import pytest
from httpx import AsyncClient
from pydantic import BaseModel

from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from shopapi.schemas.pagination import PaginationResponse
from tests.schemas import StrictCategoryListResponse
from tests.utils.parsing import parse_response_schema, assert_validation_error_detail, assert_exception_error_detail
from tests.utils.pagination import get_expected_page_count


ROUTE_NAME = "get_categories_list"


async def _get_list_categories(
        client: AsyncClient,
        api_path,
        schema: type[BaseModel] = PaginationResponse[CategoryResponseSchema],
        params: dict[str, Any] | None = None,
):
    response = await client.get(
        url=api_path(ROUTE_NAME),
        params=params,
    )
    parsed = parse_response_schema(
        response=response,
        expected_status_code=200,
        schema=schema,
    )
    return parsed


@pytest.mark.get_category_list
async def test_get_categories_response_contract(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        schema=StrictCategoryListResponse,
    )
    assert len(parsed.items) > 0


@pytest.mark.get_category_list
async def test_get_one_category_success(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total == 1
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == parsed.total

    (item,) = parsed.items
    assert item.id == category.id
    assert item.name == category.name
    assert item.slug == category.slug


@pytest.mark.get_category_list
async def test_get_list_category_success(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total == len(list_categories)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == parsed.total

    category_item = list_categories[0]
    parsed_item = next(i for i in parsed.items if i.id == category_item.id)

    assert parsed_item.id == category_item.id
    assert parsed_item.name == category_item.name
    assert parsed_item.slug == category_item.slug


@pytest.mark.get_category_list
async def test_get_category_filter_empty_page(
        auth_client: AsyncClient,
        category: CategoryModel,
        api_path,
):
    query_params = {
        "page": 10
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    assert parsed.total == 1
    assert parsed.page == int(query_params["page"])
    assert parsed.page_size == 20
    assert parsed.items == []


@pytest.mark.get_category_list
@pytest.mark.parametrize(
    "sort_by, order",
    [
        ("name", "desc"), ("name", "asc"),
        ("slug", "desc"), ("slug", "asc"),
    ]
)
async def test_get_categories_sorting(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        sort_by: Literal["name", "slug"],
        order: Literal["desc", "asc"],
        api_path,
):
    query_params = {
        "sort_by": sort_by,
        "order": order,
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    assert parsed.total == len(list_categories)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(list_categories),
        page=1,
        page_size=20,
    )

    expected_ids = [
        cat.id
        for cat in sorted(
            list_categories,
            key=lambda cat: (getattr(cat, sort_by), cat.id),
            reverse=(order == "desc")
        )
    ]
    actual_ids = [item.id for item in parsed.items]
    assert actual_ids == expected_ids


""" Test Pagination """
@pytest.mark.get_category_list
@pytest.mark.parametrize(
    ("page", "page_size"), [
        pytest.param(1, 2, id="first_page"),
        pytest.param(2, 2, id="second_page"),
        pytest.param(1, 100, id="page_size_greater_than_total"),
        pytest.param(99, 2, id="page_beyond_total_empty"),
    ],
)
async def test_get_categories_pagination(
    auth_client: AsyncClient,
    list_categories: list[CategoryModel],
    api_path,
    page: int,
    page_size: int,
):
    query_params = {
        "page": page,
        "page_size": page_size,
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    assert parsed.total == len(list_categories)
    assert parsed.page == page
    assert parsed.page_size == page_size
    assert len(parsed.items) == get_expected_page_count(
        total=len(list_categories),
        page=page,
        page_size=page_size,
    )


@pytest.mark.get_category_list
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value",
    [
        pytest.param("page", 1.5, id="page-float-value"),
        pytest.param("page", "test!@#", id="page-string-value"),
        pytest.param("page", "", id="page-empty-str-value"),
        pytest.param("page", "   ", id="page-whitespace-only-value"),
        pytest.param("page", True, id="page-boolean-value"),
        pytest.param("page", None, id="page-None-value"),
        pytest.param("page", "null", id="page-json-null-value"),
        pytest.param("page", {}, id="page-dict-value"),

        pytest.param("page_size", 1.5, id="page_size-float-value"),
        pytest.param("page_size", "test!@#", id="page_size-string-value"),
        pytest.param("page_size", "", id="page_size-empty-str-value"),
        pytest.param("page_size", "   ", id="page_size-whitespace-only-value"),
        pytest.param("page_size", True, id="page_size-boolean-value"),
        pytest.param("page_size", None, id="page_size-None-value"),
        pytest.param("page_size", "null", id="page_size-json-null-value"),
        pytest.param("page_size", {}, id="page_size-dict-value"),
    ]
)
async def test_get_product_pagination_invalid_types(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        query_name: Any,
        query_value: Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            query_name: query_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer",
    )


@pytest.mark.get_category_list
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value",
    [
            pytest.param("page", 0, id="page-zero-value"),
            pytest.param("page", -1, id="page-negative-value"),

            pytest.param("page_size", 0, id="page_size-zero-value"),
            pytest.param("page_size", -1, id="page_size-negative-value"),
    ]
)
async def test_get_categories_pagination_under_min_value(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        query_name: Literal["page", "page_size"],
        query_value:int,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            query_name: query_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 1",
    )


@pytest.mark.get_category_list
@pytest.mark.negative
async def test_get_categories_page_size_exceeds_max(
        auth_client: AsyncClient,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "page_size": 101
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be less than or equal to 100",
    )


""" Test Field search """
@pytest.mark.get_category_list
@pytest.mark.parametrize(
    "transform",
    [
        pytest.param(lambda s: s, id="original-value"),
        pytest.param(lambda s: f"    {s}    ", id="whitespace-value"),
        pytest.param(str.upper, id="upper-value"),
    ]
)
async def test_get_categories_filter_search(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        transform,
        api_path,
):
    assert len(list_categories) > 0

    target_category = list_categories[0]
    base_name = target_category.name.lower().removeprefix("test ")
    search_name = transform(base_name)

    query_params = {
        "search": search_name,
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    clean_name = base_name.strip().lower()
    expected_ids = [
        cat.id for cat in list_categories
        if clean_name in cat.name.lower()
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_category_list
@pytest.mark.negative
@pytest.mark.parametrize(
    "search",
    [
        pytest.param("", id="category_id-empty-str-value"),
        pytest.param(None, id="category_id-None-value"),
    ]
)
async def test_get_categories_filter_search_invalid_types(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        search: Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "search": search
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character",
    )


@pytest.mark.get_category_list
@pytest.mark.negative
async def test_get_categories_filter_search_min_value(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    query_params = {
        "search": "a",
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [
        cat.id for cat in list_categories
        if query_params["search"].lower() in cat.name.lower()
    ]
    actual_ids = [i.id for i in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(expected_ids),
    )


@pytest.mark.get_category_list
async def test_get_categories_filter_search_max_value(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    query_params = {
        "search": "a" * 100,
    }
    parsed = await _get_list_categories(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [
        cat.id for cat in list_categories
        if query_params["search"] in cat.name
    ]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(expected_ids),
    )


@pytest.mark.get_category_list
@pytest.mark.negative
async def test_get_categories_filter_search_exceeds_max_value(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    query_params = {
        "search": "a" * 101,
    }
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params=query_params
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at most 100 characters"
    )


@pytest.mark.get_category_list
@pytest.mark.negative
@pytest.mark.parametrize(
    "sort_by_value",
    [
        pytest.param(15, id="sort_by-float-alue"),
        pytest.param(1.5, id="sort_by-float-value"),
        pytest.param("test!@#", id="sort_by-string-value"),
        pytest.param("", id="sort_by-empty-str-value"),
        pytest.param("   ", id="sort_by-whitespace-only-value"),
        pytest.param(True, id="sort_by-boolean-value"),
        pytest.param(None, id="sort_by-None-value"),
        pytest.param("null", id="sort_by-json-null-value"),
        pytest.param({}, id="sort_by-dict-value"),
    ]
)
async def test_get_categories_filter_sort_by_invalid_types(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        sort_by_value: Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "sort_by": sort_by_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be 'name' or 'slug'",
    )


@pytest.mark.get_category_list
@pytest.mark.negative
@pytest.mark.parametrize(
    "order_value",
    [
        pytest.param(15, id="order-float-alue"),
        pytest.param(1.5, id="order-float-value"),
        pytest.param("test!@#", id="order-string-value"),
        pytest.param("", id="order-empty-str-value"),
        pytest.param("   ", id="order-whitespace-only-value"),
        pytest.param(True, id="order-boolean-value"),
        pytest.param(None, id="order-None-value"),
        pytest.param("null", id="order-json-null-value"),
        pytest.param({}, id="order-dict-value"),
    ]
)
async def test_get_category_filter_order_invalid_types(
        auth_client: AsyncClient,
        list_categories: list[CategoryModel],
        order_value: Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "order": order_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be 'desc' or 'asc'",
    )


""" Authorization Test """
@pytest.mark.get_category_list
@pytest.mark.negative
async def test_get_category_unauthorized(
        client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    response = await client.get(
        url=api_path(ROUTE_NAME),
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_category_list
@pytest.mark.negative
async def test_get_category_invalid_token(
        client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    response = await client.get(
        url=api_path(ROUTE_NAME),
        headers={
            "Authorization": "invalid-token",
        }
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_category_list
async def test_get_category_admin_token(
        admin_client: AsyncClient,
        list_categories: list[CategoryModel],
        api_path,
):
    await _get_list_categories(
        client=admin_client,
        api_path=api_path,
    )