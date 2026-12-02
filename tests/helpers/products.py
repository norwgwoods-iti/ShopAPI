from dataclasses import dataclass

from httpx import AsyncClient
from pydantic import BaseModel

from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from shopapi.models import ProductModel, CategoryModel
from shopapi.schemas.product import ProductResponseSchema, ProductResponseCreateSchema, ProductListResponseSchema
from tests.utils.parsing import parse_response_schema
from tests.helpers.categories import create_category
from tests.schemas import StrictProductListResponse
from tests.utils.payloads import make_product_payload


@dataclass
class ProductSpec:
    category: CategoryModel
    name: str
    price: Decimal


# async def create_product(
#     db_session: AsyncSession,
#     *,
#     category: CategoryModel,
#     name: str = "Test product",
#     price: Decimal | str = "1000.00",
#     description: str = "Product for testing",
#     stock: int = 30,
#     is_active: bool = True,
# ) -> ProductModel:
#     product = ProductModel(
#         category_id=category.id,
#         name=name,
#         description=description,
#         price=Decimal(price),
#         stock=stock,
#         is_active=is_active,
#     )
#     db_session.add(product)
#     await db_session.flush()
#     return product


async def create_product(
    db_session: AsyncSession,
    *,
    category: CategoryModel,
    name: str = "Test product",
    price: Decimal | str = "1000.00",
    description: str = "Product for testing",
    stock: int = 30,
    is_active: bool = True,
) -> ProductModel:
    payload = make_product_payload(
        category_id=category.id,
        name=name,
        description=description,
        price=price,
        stock=stock,
        is_active=is_active,
    )
    payload["price"] = Decimal(payload["price"])

    product = ProductModel(**payload)
    db_session.add(product)
    await db_session.flush()
    return product


async def create_products(db_session) -> list[ProductModel]:
    categories = [
        await create_category(
            db_session,
            name=f"Test category {i}",
            slug=f"test-category-{i}",
        ) for i in range(1,6)
    ]
    db_session.add_all(categories)
    await db_session.flush()

    specs = [
        ProductSpec(categories[0], "Test product 1", Decimal("1000.00")),
        ProductSpec(categories[1], "Test product 2", Decimal("2000.00")),
        ProductSpec(categories[1], "Test product 3", Decimal("3000.00")),
        ProductSpec(categories[2], "Test product 4", Decimal("1100.00")),
        ProductSpec(categories[3], "Test product 5", Decimal("6700.23")),
        ProductSpec(categories[4], "Test product 6", Decimal("6700.23")),
        ProductSpec(categories[4], "Test product 2", Decimal("4500.09")),
    ]
    products = [
        ProductModel(
            category_id=spec.category.id,
            name=spec.name,
            description="Product for testing",
            price=Decimal(spec.price),
            stock=10,
            is_active=True,
        ) for spec in specs
    ]
    db_session.add_all(products)
    await db_session.flush()
    return products


async def get_list_product_parsed(
        client: AsyncClient,
        api_path,
        *,
        schema: type[BaseModel] = ProductListResponseSchema,
        status_code: int = 200,
):
    response = await client.get(
        url=api_path("get_products_list"),
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
    return parsed


async def get_product_parsed(
        client: AsyncClient,
        api_path,
        *,
        product_id: int = 1,
        schema: type[BaseModel] = ProductResponseSchema,
        status_code: int = 200,
):
    response = await client.get(
        url=api_path("get_product_item", product_id=product_id),
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
    return parsed


async def post_product_parsed(
        client: AsyncClient,
        api_path,
        payload: dict[str, Any],
        *,
        schema: type[BaseModel] = ProductResponseSchema,
        status_code: int = 201,
):
    response = await client.post(
        url=api_path("post_product"),
        json=payload
    )
    parsed = parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )
    return parsed


async def patch_product_and_parse(
        client: AsyncClient,
        product_id: int,
        payload: dict[str, Any],
        *,
        api_path,
        status_code: int = 200,
        schema: type[BaseModel] = ProductResponseSchema,
):
    json_payload = {
        k: str(v) if isinstance(v, Decimal) else v
        for k, v in payload.items()
    }
    response = await client.patch(
        url=api_path("patch_product_item", product_id=product_id),
        json=json_payload
    )
    return parse_response_schema(
        response=response,
        schema=schema,
        expected_status_code=status_code
    )