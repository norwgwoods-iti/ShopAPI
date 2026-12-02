from typing import TypeVar, Generic

from pydantic import BaseModel, ConfigDict

T = TypeVar('T')


class PaginationResponse(BaseModel, Generic[T]):
    total: int
    page: int
    page_size: int
    items: list[T]

    model_config = ConfigDict(from_attributes=True)
