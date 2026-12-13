from fastapi import APIRouter, HTTPException, status, Depends, Path
from sqlalchemy import select, or_
from sqlalchemy.exc import IntegrityError

from shopapi.core.dependencies import get_current_admin, SessionDep, get_current_user, PaginationDep, \
    CategoryFilterDep
from shopapi.models.category import CategoryModel
from shopapi.schemas.category import CategoryResponseSchema, CategoryCreateSchema, \
    CategoryUpdateSchema
from shopapi.schemas.pagination import PaginationResponse
from shopapi.services.categories import list_categories_paginated


admin_router = APIRouter(
    prefix="/admin/categories",
    tags=["Admin-categories"],
    dependencies=[Depends(get_current_admin)],
)


@admin_router.post(
    path="/",
    name="admin_post_category",
    response_model=CategoryResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_category(
        session: SessionDep,
        form_data: CategoryCreateSchema,
):
    existing_category = (
        await session.execute(
            select(CategoryModel)
            .where(
                or_(
                    CategoryModel.name == form_data.name,
                    CategoryModel.slug == form_data.slug,
                )
            )
        )
    ).scalar_one_or_none()

    if existing_category:
        if form_data.name == existing_category.name:
            msg = f"Category with name='{form_data.name}' already exists"
        else:
            msg = f"Category with slug='{form_data.slug}' already exists"
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": msg
            }
        )

    new_category = CategoryModel(**form_data.model_dump())
    session.add(new_category)

    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": f"Category with name='{form_data.name}' or slug={form_data.slug} already exists"
            }
        )from e
    await session.refresh(new_category)

    return new_category


@admin_router.patch(
    path="/{category_id}",
    name="admin_patch_category",
    response_model=CategoryResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def update_category(
        session: SessionDep,
        form_data: CategoryUpdateSchema,
        category_id: int = Path(ge=1),
):
    category = await session.get(CategoryModel, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Category with id='{category_id}' not found"
            }
        )
    update_data = form_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "No fields provided for update",
            }
        )

    for field, value in update_data.items():
        setattr(category, field, value)

    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": f"Category with name='{form_data.name}' already exists"
            }
        ) from e

    await session.refresh(category)
    return category


@admin_router.delete(
    path="/{category_id}",
    name="admin_delete_category",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def update_category(
        session: SessionDep,
        category_id: int,
):
    category = await session.get(CategoryModel, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Category with id='{category_id}' not found"
            }
        )
    await session.delete(category)
    await session.commit()




router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    path="/",
    name="get_categories_list",
    response_model=PaginationResponse[CategoryResponseSchema],
    status_code=status.HTTP_200_OK,
)
async def get_categories(
        session: SessionDep,
        pagination: PaginationDep,
        filters: CategoryFilterDep,
):
    return await list_categories_paginated(
        session=session,
        pagination=pagination,
        **filters.model_dump(),
    )


@router.get(
    path="/{category_id}",
    name="get_category_by_id",
    response_model=CategoryResponseSchema
)
async def get_category(
        session: SessionDep,
        category_id: int = Path(ge=1)
):
    category = await session.get(CategoryModel, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Category with id='{category_id}' not found"
            }
        )

    return category