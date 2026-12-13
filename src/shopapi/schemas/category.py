from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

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

    @model_validator(mode="before")
    @classmethod
    def validate_null_fields(cls, data):
        if not isinstance(data, dict):
            return data

        for field, value in data.items():
            if value is None:
                raise ValueError(f'"{field}" cannot be null')

        return data