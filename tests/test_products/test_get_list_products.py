import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import allure
import logging
import operator

from decimal import Decimal
from typing import Any, Literal, Callable

from shopapi.models import ProductModel
from tests.schemas import StrictProductListResponse
from tests.utils.parsing import assert_validation_error_detail, assert_exception_error_detail
from tests.utils.parsing import parse_response_schema
from tests.helpers.products import get_list_product_parsed
from tests.utils.pagination import get_expected_page_count


ROUTE_NAME = "get_products_list"


logger = logging.getLogger(__name__)


@pytest.mark.get_products
async def test_get_products_response_contract(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        schema=StrictProductListResponse
    )
    assert len(parsed.items) > 0


@pytest.mark.get_products
async def test_get_products_price_keeps_two_decimals(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path: Callable[[str], Any]
):
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.price.as_tuple().exponent == -2


@pytest.mark.get_products
async def test_get_product_datetime_is_aware(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path: Callable[[str], Any]
):
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path
    )
    for item in parsed.items:
        assert item.created_at.tzinfo is not None


@pytest.mark.get_products
async def test_get_one_product_success(
        auth_client: AsyncClient,
        product: ProductModel,
        api_path: Callable[[str], Any]
):
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total == 1
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == parsed.total

    (item,) = parsed.items
    assert item.id == product.id
    assert item.category_id == product.category_id
    assert item.name == product.name
    assert item.description == product.description
    assert item.price == product.price
    assert item.stock == product.stock
    assert item.is_active == product.is_active


@pytest.mark.get_products
async def test_get_list_products_success(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path: Callable[[str], Any]
):
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path
    )
    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == parsed.total

    product_item = products[0]
    parsed_item = next(i for i in parsed.items if i.id == product_item.id)

    assert parsed_item.id == product_item.id
    assert parsed_item.category_id == product_item.category_id
    assert parsed_item.name == product_item.name
    assert parsed_item.description == product_item.description
    assert Decimal(parsed_item.price) == Decimal(product_item.price)
    assert parsed_item.stock == product_item.stock
    assert parsed_item.is_active == product_item.is_active


@pytest.mark.get_products
async def test_get_hide_product(
        auth_client: AsyncClient,
        products: list[ProductModel],
        product: ProductModel,
        db_session: AsyncSession,
        api_path: Callable[[str], Any]
):
    setattr(product, "is_active", False)
    await db_session.commit()

    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path
    )
    expected_ids = [p.id for p in products]
    actual_ids = [p.id for p in parsed.items]

    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
@pytest.mark.parametrize(
    "category_index",
    [
            pytest.param(0, id="category-1"),
            pytest.param(1, id="category-2"),
            pytest.param(2, id="category-3"),
            pytest.param(3, id="category-4"),
            pytest.param(4, id="category-5"),
    ]
)
@allure.epic("ShopAPI")
@allure.feature("Products")
@allure.story("Фильтрация списка продуктов")
@allure.severity(allure.severity_level.NORMAL)
async def test_get_products_filter_category_id(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
        category_index: int
):
    category_ids = sorted({p.category_id for p in products})
    category_id = category_ids[category_index]

    allure.dynamic.title(
        f"Фильтрация продуктов по category_id={category_id}"
    )
    allure.dynamic.parameter("category_id", category_id)

    with allure.step("Подготовить ожидаемые данные"):

        expected_ids = {
            p.id for p in products
            if p.category_id == category_id
        }
        logger.info(
            "Категория ID=%s. Ожидаемые ID продуктов: %s",
            category_id,
            sorted(expected_ids),
        )
        logger.info(
            "Ожидаемое количество продуктов: %s",
            len(expected_ids),
        )
    with allure.step("Отправить GET-запрос с фильтром category_id"):

        response = await auth_client.get(
            url=api_path(ROUTE_NAME),
            params={
                "category_id": category_id,
            }
        )
        logger.info(
            "GET %s | status_code=%s",
            response.request.url,
            response.status_code,
        )

        allure.attach(
            response.text,
            name="Response body",
            attachment_type=allure.attachment_type.TEXT,
        )

    with allure.step("Проверить схему и статус ответа"):

        parsed = parse_response_schema(
            response=response,
            schema=StrictProductListResponse,
            expected_status_code=200
        )

        logger.info("Схема ответа успешно проверена")

    with allure.step("Проверить состав полученных продуктов"):

        actual_ids = {p.id for p in parsed.items}

        logger.info(
            "Фактические ID продуктов: %s",
            sorted(actual_ids),
        )

        allure.attach(
            f"Expected IDs: {sorted(expected_ids)}\n"
            f"Actual IDs: {sorted(actual_ids)}",
            name="Сравнение ID продуктов",
            attachment_type=allure.attachment_type.TEXT,
        )

        assert actual_ids == expected_ids, (
            f"Неверный состав продуктов для category_id={category_id}. "
            f"Ожидалось: {sorted(expected_ids)}, "
            f"получено: {sorted(actual_ids)}",
        )

    with allure.step("Проверить общее количество продуктов"):

        assert parsed.total == len(expected_ids)

        logger.info(
            "Общее количество продуктов совпадает: %s",
            parsed.total,
        )

    with allure.step("Проверить параметры пагинации"):

        assert parsed.page == 1
        assert parsed.page_size == 20
        assert len(parsed.items) == min(
            parsed.total,
            parsed.page_size
        )

        logger.info(
            "Пагинация успешно проверена: page=%s, page_size=%s",
            parsed.page,
            parsed.page_size,
        )


@pytest.mark.get_products
async def test_get_products_filter_min_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "min_price": 2000.00,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [p.id for p in products if p.price >= query_params["min_price"]]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=parsed.total,
    )


@pytest.mark.get_products
async def test_get_products_filter_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "max_price": 1200.00,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [p.id for p in products if p.price <= query_params["max_price"]]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=parsed.total,
    )


@pytest.mark.get_products
async def test_get_products_filter_min_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "min_price": 1500.00,
        "max_price": 2000.00,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [
        p.id for p in products
        if p.price >= query_params["min_price"]
           and p.price <= query_params["max_price"]
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=parsed.total,
    )


@pytest.mark.get_products
@pytest.mark.parametrize(
    "sort_by, order",
    [
        ("price", "desc"), ("price", "asc"),
        ("name", "desc"), ("name", "asc"),
        ("created_at", "desc"), ("created_at", "asc"),
    ]
)
async def test_get_products_sorting(
        auth_client: AsyncClient,
        products: list[ProductModel],
        sort_by: Literal["price", "name", "created_at"],
        order: Literal["desc", "asc"],
        api_path,
):
    query_params = {
        "sort_by": sort_by,
        "order": order,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=parsed.total,
    )
    expected_ids = [
        p.id
        for p in sorted(
            products,
            key=lambda p: (getattr(p, sort_by), p.id),
            reverse=(order == "desc")
        )
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)


""" Test Field category_id """
@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(1.5, id="category_id-float-value"),
        pytest.param("test!@#", id="category_id-string-value"),
        pytest.param("", id="category_id-empty-str-value"),
        pytest.param("   ", id="category_id-whitespace-only-value"),
        pytest.param(True, id="category_id-boolean-value"),
        pytest.param(None, id="category_id-None-value"),
        pytest.param("null", id="category_id-json-null-value"),
        pytest.param({}, id="category_id-dict-value"),
    ]
)
async def test_get_product_filter_category_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        category_id_value:Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "category_id": category_id_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer",
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_products_filter_incorrect_category_id(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "category_id": 9999999
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    for item in parsed.items:
        assert item is None


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "category_id_value",
    [
        pytest.param(0, id="category_id-zero-value"),
        pytest.param(-1, id="category_id-negative-value"),
    ]
)
async def test_get_products_filter_category_under_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        category_id_value: int,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "category_id": category_id_value
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 1",
    )


""" Test Pagination """
@pytest.mark.get_products
@pytest.mark.parametrize(
    ("page", "page_size"),
    [
        pytest.param(1, 2, id="first_page"),
        pytest.param(2, 2, id="second_page"),
        pytest.param(1, 100, id="page_size_greater_than_total"),
        pytest.param(99, 2, id="page_beyond_total_empty"),
    ],
)
async def test_get_products_pagination(
    auth_client: AsyncClient,
    products: list[ProductModel],
    api_path,
    page: int,
    page_size: int,
):
    query_params = {
        "page": page,
        "page_size": page_size
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    assert parsed.total == len(products)
    assert parsed.page == page
    assert parsed.page_size == page_size
    assert len(parsed.items) == get_expected_page_count(
        total=parsed.total,
        page=parsed.page,
        page_size=parsed.page_size,
    )


@pytest.mark.get_products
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
        products: list[ProductModel],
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


@pytest.mark.get_products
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
async def test_get_products_pagination_under_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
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


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_page_size_exceeds_max(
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


""" Test Fields min_price/max_price """
@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value",
    [
        pytest.param("min_price", "test!@#", id="min_price-string-value"),
        pytest.param("min_price", "", id="min_price-empty-str-value"),
        pytest.param("min_price", "   ", id="min_price-whitespace-only-value"),
        pytest.param("min_price", True, id="min_price-boolean-value"),
        pytest.param("min_price", None, id="min_price-None-value"),
        pytest.param("min_price", "null", id="min_price-json-null-value"),
        pytest.param("min_price", {}, id="min_price-dict-value"),

        pytest.param("max_price", "test!@#", id="max_price-string-value"),
        pytest.param("max_price", "", id="max_price-empty-str-value"),
        pytest.param("max_price", "   ", id="max_price-whitespace-only-value"),
        pytest.param("max_price", True, id="max_price-boolean-value"),
        pytest.param("max_price", None, id="max_price-None-value"),
        pytest.param("max_price", "null", id="max_price-json-null-value"),
        pytest.param("max_price", {}, id="max_price-dict-value"),
    ]
)
async def test_get_product_filter_field_min_max_price_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        query_name: Literal["min_price", "max_price"],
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
        message_error="Input should be a valid decimal"
    )


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "filter_price",
    [
            pytest.param("min_price", id="min_price-negative-value"),

            pytest.param("max_price", id="max_price-negative-value"),
    ]
)
async def test_get_products_filter_price_under_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        filter_price: Literal["min_price", "max_price"],
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            filter_price: -1
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than 0",
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_min_more_max_price(
        auth_client: AsyncClient,
        api_path,
):
    query_params={
        "min_price": 3000.00,
        "max_price": 2000.00
    }
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params=query_params
    )
    assert_exception_error_detail(
        response=response,
        expected_status_code=422,
        message_error="The minimum price must be less than the maximum price"
    )


@pytest.mark.get_products
async def test_get_product_filter_min_equal_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params={
        "min_price": 2000.00,
        "max_price": 2000.00
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [
        p.id for p in products
        if p.price == query_params["min_price"] and p.price == query_params["max_price"]
    ]
    actual_ids = [item.id for item in parsed.items]

    assert set(actual_ids) == set(expected_ids)


""" Test Field min_price/max_price (min value) """
@pytest.mark.get_products
@pytest.mark.parametrize(
    "filter_name, op",
    [
        pytest.param("min_price",operator.ge, id="min_price-min-value"),
        pytest.param("max_price", operator.le, id="max_price-min-value"),
    ]
)
async def test_get_product_filter_min_max_price_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        filter_name: Literal["min_price", "max_price"],
        op: Callable[[Any, Any], bool],
        api_path,
):
    query_params = {
        filter_name: 0.01
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [p.id for p in products if op(p.price, query_params[filter_name])]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(expected_ids),
    )


""" Test Field search """
@pytest.mark.get_products
@pytest.mark.parametrize(
    "transform",
    [
        pytest.param(lambda s: s, id="original-value"),
        pytest.param(lambda s: f"    {s}    ", id="whitespace-value"),
        pytest.param(str.upper, id="upper-value"),
    ]
)
async def test_get_products_filter_search(
        auth_client: AsyncClient,
        products: list[ProductModel],
        transform,
        api_path,
):
    assert len(products) > 0

    target_category = products[0]
    base_name = target_category.name.lower().removeprefix("test ")
    search_name = transform(base_name)

    query_params = {
        "search": search_name,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    clean_name = base_name.strip().lower()
    expected_ids = [
        p.id for p in products
        if clean_name in p.name.lower()
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "search",
    [
        pytest.param("", id="category_id-empty-str-value"),
        pytest.param(None, id="category_id-None-value"),
    ]
)
async def test_get_product_filter_search_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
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


@pytest.mark.get_products
async def test_get_product_filter_search_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "search": "a",
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [p.id for p in products if query_params["search"].lower() in p.name.lower()]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(expected_ids),
    )


@pytest.mark.get_products
async def test_get_product_filter_search_max_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    query_params = {
        "search": "a" * 100,
    }
    parsed = await get_list_product_parsed(
        client=auth_client,
        api_path=api_path,
        params=query_params,
    )
    expected_ids = [p.id for p in products if query_params["search"] in p.name]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == get_expected_page_count(
        total=len(expected_ids),
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_search_exceeds_max_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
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


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "sort_by",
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
async def test_get_product_filter_sort_by_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        sort_by: Any,
        api_path,
):
    response = await auth_client.get(
        url=api_path(ROUTE_NAME),
        params={
            "sort_by": sort_by
        }
    )
    assert_validation_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be 'price', 'name' or 'created_at'",
    )


@pytest.mark.get_products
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
async def test_get_product_filter_order_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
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
@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_unauthorized(
        client: AsyncClient,
        products: list[ProductModel],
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


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_invalid_token(
        client: AsyncClient,
        products: list[ProductModel],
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


@pytest.mark.get_products
async def test_get_product_admin_token(
        admin_client: AsyncClient,
        products: list[ProductModel],
        api_path,
):
    await get_list_product_parsed(
        client=admin_client,
        api_path=api_path,
    )