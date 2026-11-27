import logging
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import allure

from datetime import datetime
from decimal import Decimal
from typing import Any

from shopapi.models import ProductModel
from tests.schemas import StrictProductListResponse
from tests.utils.parsing import assert_system_error_detail, assert_error_detail
from tests.utils.parsing import parse_response_schema
from tests.helpers.products import get_list_products_parsed


logger = logging.getLogger(__name__)


@pytest.mark.get_products
async def test_get_products_response_contract(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    assert isinstance(parsed.total, int)
    assert isinstance(parsed.page, int)
    assert isinstance(parsed.page_size, int)
    assert isinstance(parsed.items, list)

    for item in parsed.items:
        assert isinstance(item.id, int)
        assert isinstance(item.category_id, int)
        assert isinstance(item.name, str)
        assert isinstance(item.description, str | None)
        assert isinstance(item.price, Decimal)
        assert isinstance(item.stock, int)
        assert isinstance(item.is_active, bool)
        assert isinstance(item.created_at, datetime)


@pytest.mark.get_products
async def test_get_products_price_keeps_two_decimals(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    for item in parsed.items:
        assert item.price.as_tuple().exponent == -2


@pytest.mark.update_product
async def test_get_product_datetime_is_aware(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    for item in parsed.items:
        assert item.created_at.tzinfo is not None


@pytest.mark.get_products
async def test_get_one_product_success(
        auth_client: AsyncClient,
        product,
        api_path
):
    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    assert parsed.total == 1
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == parsed.total

    for item in parsed.items:
        assert item.id == product.id
        assert item.category_id == product.category_id
        assert item.name == product.name
        assert item.description == product.description
        assert Decimal(item.price) == Decimal(product.price)
        assert item.stock == product.stock
        assert item.is_active == product.is_active


@pytest.mark.get_products
async def test_get_products_success(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == 20
    assert len(parsed.items) == len(products)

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
async def test_check_get_hide_product(
        auth_client: AsyncClient,
        products: list[ProductModel],
        product,
        db_session: AsyncSession,
        api_path
):
    setattr(product, "is_active", False)
    await db_session.commit()

    parsed = await get_list_products_parsed(
        client=auth_client,
        api_path=api_path,
    )
    expected_ids = [p.id for p in products]
    actual_ids = [p.id for p in parsed.items]

    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
async def test_get_products_filter_empty_page(
        auth_client: AsyncClient,
        product,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "page": 9
        },
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_page = response.request.url.params.get("page")

    assert parsed.total == 1
    assert parsed.page == int(query_page)
    assert parsed.page_size == 20
    assert parsed.items == []


@pytest.mark.get_products
async def test_get_products_filter_page_size(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "page_size": 2,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_page_size = int(response.request.url.params.get("page_size"))

    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == query_page_size
    if len(products) >= query_page_size:
        assert len(parsed.items) == query_page_size
    else:
        assert len(parsed.items) == len(products)


@pytest.mark.get_products
async def test_get_products_filter_page_have_product(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    query_params = {
        "page": 2,
        "page_size": 2,
    }
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params=query_params
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_params = response.request.url.params
    query_page = int(query_params.get("page"))
    query_page_size = int(query_params.get("page_size"))

    assert parsed.total == len(products)
    assert parsed.page == query_page
    assert parsed.page_size == query_page_size

    if parsed.total >= query_page_size:
        assert len(parsed.items) == query_page_size
    else:
        assert len(parsed.items) == len(products)


@pytest.mark.get_products
@pytest.mark.parametrize(
        "category_index", [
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
            url=api_path(f"get_list_products"),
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
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "min_price": 2000.00,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_min_price = Decimal(response.request.url.params.get("min_price"))

    expected_ids = [p.id for p in products if p.price >= query_min_price]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


@pytest.mark.get_products
async def test_get_products_filter_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "max_price": 1200.00,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_max_price = Decimal(response.request.url.params.get("max_price"))

    expected_ids = [p.id for p in products if p.price <= query_max_price]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


@pytest.mark.get_products
async def test_get_products_filter_min_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    query_params = {
        "min_price": 1500.00,
        "max_price": 2000.00,
    }
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params=query_params
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_params = response.request.url.params
    query_min_price = Decimal(query_params.get("min_price"))
    query_max_price = Decimal(query_params.get("max_price"))

    expected_ids = [
        p.id for p in products
        if p.price >= query_min_price
           and p.price <= query_max_price
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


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
        products
        , sort_by, order,
api_path):
    query_params = {
        "sort_by": sort_by,
        "order": order,
    }
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params=query_params
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(products)

    expected_ids = [
        p.id
        for p in sorted(
            products,
            key=lambda p: (getattr(p, sort_by), p.id),
            reverse=(order == "desc")
        )
    ]
    actual_ids = [item.id for item in parsed.items]

    assert actual_ids == expected_ids


""" Check Field category_id/page/page_size """
@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value", [

        pytest.param("category_id", 1.5, id="category_id-float-value"),
        pytest.param("category_id", "test!@#", id="category_id-string-value"),
        pytest.param("category_id", "", id="category_id-empty-str-value"),
        pytest.param("category_id", "   ", id="category_id-whitespace-only-value"),
        pytest.param("category_id", True, id="category_id-boolean-value"),
        pytest.param("category_id", None, id="category_id-None-value"),
        pytest.param("category_id", "null", id="category_id-json-null-value"),
        pytest.param("category_id", {}, id="category_id-dict-value"),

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
async def test_get_product_filter_field_category_page_psize_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        query_name:Any,
        query_value:Any,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            query_name: query_value
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid integer, unable to parse string as an integer",
    )


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value", [

            pytest.param("category_id", 0, id="category_id-zero-value"),
            pytest.param("category_id", -1, id="category_id-negative-value"),

            pytest.param("page", 0, id="page-zero-value"),
            pytest.param("page", -1, id="page-negative-value"),

            pytest.param("page_size", 0, id="page_size-zero-value"),
            pytest.param("page_size", -1, id="page_size-negative-value"),

    ]
)
async def test_get_products_filter_category_page_psize_under_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        query_name:str,
        query_value:int,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            query_name: query_value
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 1",
    )


""" Check Field category_id """
@pytest.mark.get_products
@pytest.mark.negative
async def test_get_products_filter_incorrect_category_id(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "category_id": 9999999
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    for item in parsed.items:
        assert item is None


""" Check Field page_size """
@pytest.mark.get_products
async def test_get_product_filter_page_size_max(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "page_size": 100
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_page_size = int(response.request.url.params.get("page_size"))

    assert parsed.total == len(products)
    assert parsed.page == 1
    assert parsed.page_size == query_page_size
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(products)


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_page_size_exceeds_max(auth_client,
                                                        api_path):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "page_size": 101
        }
    )
    assert response.status_code == 422


""" Check Field min_price/max_price """
@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value", [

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
        query_name:Any,
        query_value:Any,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            query_name: query_value
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be a valid decimal"
    )


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "query_name, query_value", [

            pytest.param("min_price", -1, id="min_price-negative-value"),

            pytest.param("max_price", -1, id="max_price-negative-value"),
    ]
)
async def test_get_products_filter_price_under_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        query_name:str,
        query_value:int,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            query_name: query_value
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be greater than or equal to 0",
    )

@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_min_more_max_price(auth_client,
                                                     api_path):
    query_params={
        "min_price": 3000.00,
        "max_price": 2000.00
    }
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params=query_params
    )
    assert_error_detail(
        response=response,
        expected_status_code=422,
        message_error="The minimum price must be less than the maximum price"
    )


@pytest.mark.get_products
async def test_get_product_filter_min_equal_max_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    query_params={
        "min_price": 2000.00,
        "max_price": 2000.00
    }
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params=query_params
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    expected_ids = [
        p.id for p in products
        if p.price == query_params["min_price"] and p.price == query_params["max_price"]
    ]
    actual_ids = [item.id for item in parsed.items]

    assert set(actual_ids) == set(expected_ids)


""" Check Field min_price """
@pytest.mark.get_products
async def test_get_product_filter_min_price_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "min_price": 0.00
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_min_price = Decimal(response.request.url.params.get("min_price"))

    expected_ids = [p.id for p in products if p.price >= query_min_price]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


""" Check Field max_price """
@pytest.mark.get_products
async def test_get_product_max_price_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "max_price": 0.00
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_max_price = Decimal(response.request.url.params.get("max_price"))

    expected_ids = [p.id for p in products if p.price <= query_max_price]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


""" Test Field search """
@pytest.mark.get_products
async def test_get_products_filter_search(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    name_product = products[1].name
    search_name = name_product.lower().lstrip('test ') # "product 2"
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": search_name,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    expected_ids = [
        p.id for p in products
        if search_name in p.name
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


@pytest.mark.get_products
async def test_get_products_filter_search_uppercase(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    name_product = products[1].name
    search_name = name_product.lower().lstrip('test ')  # "product 2"
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": search_name.upper(), # "PRODUCT 2"
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_search = str(response.request.url.params.get('search').lower().strip())
    expected_ids = [
        p.id for p in products
        if query_search in p.name
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
async def test_get_products_filter_search_space_around(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    name_product = products[1].name
    search_name = name_product.lower().lstrip('test ')  # "product 2"
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": f" {search_name} ", # " product 2 "
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_search = str(response.request.url.params.get('search').lower().strip())
    expected_ids = [
        p.id for p in products
        if query_search in p.name
    ]
    actual_ids = [item.id for item in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "search", [
        pytest.param("", id="category_id-empty-str-value"),
        pytest.param(None, id="category_id-None-value"),
    ]
)
async def test_get_product_filter_search_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        search: Any,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": search
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="String should have at least 1 character",
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_search_min_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": "g",
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_search = str(response.request.url.params.get("search"))

    expected_ids = [p.id for p in products if query_search.lower() in p.name.lower()]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


@pytest.mark.get_products
async def test_get_product_filter_search_max_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": "s"*100,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    query_search = str(response.request.url.params.get("search"))

    expected_ids = [p.id for p in products if query_search in p.name]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)

    assert parsed.total == len(expected_ids)
    assert parsed.page == 1
    assert parsed.page_size == 20
    if parsed.total >= parsed.page_size:
        assert len(parsed.items) == parsed.page_size
    else:
        assert len(parsed.items) == len(expected_ids)


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_filter_search_exceeds_max_value(
        auth_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "search": "s"*101,
        }
    )
    assert response.status_code == 422


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "sort_by", [

        pytest.param(15, id="category_id-float-alue"),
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
async def test_get_product_filter_sort_by_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        sort_by: Any,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "sort_by": sort_by
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be 'price', 'name' or 'created_at'",
    )


@pytest.mark.get_products
@pytest.mark.parametrize(
    "order", [
        "desc", "asc"
    ]
)
async def test_get_product_filter_sort_by_same_price(
        auth_client: AsyncClient,
        products: list[ProductModel],
        order,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "sort_by": "price",
            "order": order,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    expected_ids = [
        p.id
        for p in sorted(
            products,
            key=lambda p: (getattr(p, "price"), p.id),
            reverse=(order == "desc")
        )
    ]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
@pytest.mark.parametrize(
    "order", [
        "desc", "asc"
    ]
)
async def test_get_product_filter_sort_by_same_name(
        auth_client: AsyncClient,
        products: list[ProductModel],
        order,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "sort_by": "name",
            "order": order,
        }
    )
    parsed = parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )
    expected_ids = [
        p.id
        for p in sorted(
            products,
            key=lambda p: (getattr(p, "name"), p.id),
            reverse=(order == "desc")
        )
    ]
    actual_ids = [p.id for p in parsed.items]
    assert set(actual_ids) == set(expected_ids)


@pytest.mark.get_products
@pytest.mark.negative
@pytest.mark.parametrize(
    "order", [

        pytest.param(15, id="category_id-float-alue"),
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
async def test_get_product_filter_order_invalid_types(
        auth_client: AsyncClient,
        products: list[ProductModel],
        order: Any,
        api_path
):
    response = await auth_client.get(
        url=api_path("get_list_products"),
        params={
            "order": order
        }
    )
    assert_system_error_detail(
        response=response,
        expected_status_code=422,
        message_error="Input should be 'desc' or 'asc'",
    )


""" Authorization Check """
@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_unauthorized(
        client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await client.get(
        url=api_path("get_list_products"),
    )
    assert_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_products
@pytest.mark.negative
async def test_get_product_invalid_token(
        client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await client.get(
        url=api_path("get_list_products"),
        headers={
            "Authorization": "invalid-token",
        }
    )
    assert_error_detail(
        response=response,
        expected_status_code=401,
        message_error="Not authenticated"
    )


@pytest.mark.get_products
async def test_get_product_admin_token(
        admin_client: AsyncClient,
        products: list[ProductModel],
        api_path
):
    response = await admin_client.get(
        url=api_path("get_list_products"),
    )
    parse_response_schema(
        response=response,
        schema=StrictProductListResponse,
        expected_status_code=200
    )