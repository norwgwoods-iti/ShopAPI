from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


CategoryName = Annotated[
    str, StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200
    )
]
CategorySlug = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    ),
]


class CategoryResponseSchema(BaseModel):
    id:int
    name: CategoryName
    slug: CategorySlug

    model_config = ConfigDict(from_attributes=True)

class CategoryCreateSchema(BaseModel):
    name: CategoryName
    slug: CategorySlug

class CategoryUpdateSchema(BaseModel):
    name: CategoryName | None = None
    slug: CategorySlug | None = None