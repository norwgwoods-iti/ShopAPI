import pytest
from httpx import AsyncClient
from pydantic import BaseModel


from shopapi.models import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema
from shopapi.schemas.pagination import PaginationResponse
from tests.schemas import StrictCategoryListResponse
from tests.utils.parsing import parse_response_schema




async def _get_list_categories(
        auth_client: AsyncClient,
        api_path,
        schema: type[BaseModel] = PaginationResponse[CategoryResponseSchema],
):
    response = await auth_client.get(
        url=api_path("get_categories_list"),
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
        auth_client=auth_client,
        api_path=api_path,
        schema=StrictCategoryListResponse,
    )
    assert len(parsed.items) > 0
