from datetime import datetime
from decimal import Decimal

import jwt
from fastapi import HTTPException, Depends, Query
from fastapi.security import OAuth2PasswordBearer
from starlette import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated, Literal
from pydantic import BaseModel

from shopapi.db.session import get_session
from shopapi.models.enums import UserRole, OrderStatus
from shopapi.models.user import UserModel
from shopapi.core.config import settings


SessionDep = Annotated[AsyncSession, Depends(get_session)]


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login")

async def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        session: SessionDep
) -> UserModel:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        headers={"WWW-Authenticate": "Bearer"},
        detail={
            "message": "Could not validate token"
        },
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    query = select(UserModel).where(UserModel.email == email)
    result = await session.execute(query)
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception
    return user

CurrentUserDep = Annotated[UserModel, Depends(get_current_user)]


async def get_current_admin(
        current_user: Annotated[UserModel, Depends(get_current_user)]
) -> UserModel:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "message": "Admin access required"
            },
        )
    return current_user

CurrentAdminDep = Annotated[UserModel, Depends(get_current_admin)]


class PaginationParams(BaseModel):
    page: int = Query(
        default=1,
        ge=1,
        description="Page number"
    )
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Page size"
    )

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

PaginationDep = Annotated[PaginationParams, Depends()]


class ProductFilterParams(BaseModel):
    search: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    )
    min_price: Decimal | None = Query(
        default=None,
        gt=0,
    )
    max_price: Decimal | None = Query(
        default=None,
        gt=0,
    )
    sort_by: Literal["price", "name", "created_at"] = "created_at"
    order: Literal["desc", "asc"] = "desc"

ProductFilterDep = Annotated[ProductFilterParams, Depends()]


class CategoryFilterParams(BaseModel):
    search: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    )
    sort_by: Literal["name", "slug"] = "name"
    order: Literal["desc", "asc"] = "desc"

CategoryFilterDep = Annotated[CategoryFilterParams, Depends()]


class OrderFilterParams(BaseModel):
    search: str | None = Query(
        default=None,
        min_length=1,
        max_length=100
    )
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status"
    )
    date_from: datetime | None = Query(
        default=None,
    )
    date_to: datetime | None = Query(
        default=None,
    )
    sort_by: Literal["status", "total_amount", "created_at"] = "created_at"
    order: Literal["desc", "asc"] = "desc"

OrderFilterDep = Annotated[OrderFilterParams, Depends()]