from fastapi import HTTPException, APIRouter, Query, status, Depends, Path
from sqlalchemy.exc import IntegrityError

from shopapi.core.dependencies import PaginationDep, SessionDep, get_current_admin, \
    get_current_user, ProductFilterDep
from shopapi.models import CategoryModel
from shopapi.models.product import ProductModel
from shopapi.schemas.pagination import PaginationResponse
from shopapi.schemas.product import (ProductResponseSchema, ProductCreateSchema,
                                     ProductUpdateSchema, ProductStatusUpdateResponseSchema, ProductStatusUpdateSchema)
from shopapi.services.products import list_products_paginated


admin_router = APIRouter(
    prefix="/admin/products",
    tags=["Admin-products"],
    dependencies=[Depends(get_current_admin)]
)


@admin_router.post(
    path="/",
    name="admin_post_product",
    response_model=ProductResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
        product: ProductCreateSchema,
        session: SessionDep,
):
    new_product = ProductModel(**product.model_dump())

    category = await session.get(CategoryModel, new_product.category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Category with id={new_product.category_id} not found"
            }
        )
    session.add(new_product)

    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
               "message": "Product violates integrity constraints",
            }
        ) from e

    await session.refresh(new_product)
    return new_product


@admin_router.patch(
    path="/{product_id}",
    name="admin_patch_product_item",
    response_model=ProductResponseSchema,
    status_code=status.HTTP_200_OK,
)
async def update_product(
        session: SessionDep,
        product_id: int,
        form_data: ProductUpdateSchema,
):
    product = await session.get(ProductModel, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Product with id='{product_id}' not found",
            }
        )
    update_data = form_data.model_dump(exclude_unset=True)

    if "category_id" in update_data:
        category = await session.get(CategoryModel, update_data["category_id"])

        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "message": f"Category with id={update_data['category_id']} not found"
                }
            )
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "No fields provided for update",
            }
        )
    for field, value in update_data.items():
        setattr(product, field, value)

    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": f"Product with id='{product_id}' was not updated",
            }
        ) from e

    await session.refresh(product)
    return product


@admin_router.delete(
    path="/{product_id}",
    name="admin_delete_product",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_product(
        session: SessionDep,
        product_id: int,
):
    product = await session.get(ProductModel, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Product with id='{product_id}' not found",
            }
        )
    await session.delete(product)
    await session.commit()


@admin_router.patch(
    path="/{product_id}/status",
    name="admin_patch_product_item_status",
    status_code=status.HTTP_200_OK,
    response_model=ProductStatusUpdateResponseSchema,
)
async def switch_product_status(
        session: SessionDep,
        product_id: int,
        form_data: ProductStatusUpdateSchema,
):
    product = await session.get(ProductModel, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Product with id='{product_id}' not found",
            }
        )
    product.is_active = form_data.is_active
    await session.commit()

    return product




router = APIRouter(
    prefix="/products",
    tags=["Products"],
    dependencies=[Depends(get_current_user)]
)


@router.get(
    path="/{product_id}",
    name="get_product_item",
    response_model=ProductResponseSchema
)
async def get_product(
        session: SessionDep,
        product_id: int = Path(ge=1),
):
    product = await session.get(ProductModel, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Product with id='{product_id}' not found",
            }
        )
    return product


@router.get(
    path="/",
    name="get_products_list",
    response_model=PaginationResponse[ProductResponseSchema],
)
async def get_products(
        session: SessionDep,
        pagination: PaginationDep,
        filters: ProductFilterDep,
        category_id: int | None = Query(default=None, ge=1),
):
    return await list_products_paginated(
        session=session,
        pagination=pagination,
        category_id=category_id,
        **filters.model_dump(),
    )




