import asyncio
import sys
from collections.abc import Callable, Mapping

from uuid import uuid4
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from shopapi.core.config import settings
from shopapi.core.security import hash_password
from shopapi.db.base import Base
from shopapi.db.session import get_session
from shopapi.main import app as fastapi_app
from shopapi.models import CategoryModel, ProductModel, UserModel, CartModel
from shopapi.models.enums import UserRole
from tests.utils.payloads import make_cart_payload, make_product_payload, make_update_product_payload, make_category_payload
from tests.helpers.categories import create_category, create_list_categories
from tests.helpers.products import create_product, create_products



""" SelectorEventLoop для Windows """
def pytest_asyncio_loop_factories(
    config: pytest.Config, item: pytest.Item
) -> Mapping[str, Callable[[], asyncio.AbstractEventLoop]]:
    if sys.platform == "win32":
        return {"selector": asyncio.SelectorEventLoop}
    return {"default": asyncio.new_event_loop}


test_engine =  create_async_engine(settings.test_database_url)

TestSession = async_sessionmaker(
    bind=test_engine,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(scope="session")
def app():
    return fastapi_app


@pytest_asyncio.fixture
async def app_override(
        app,
        db_session
):
    async def override():
        yield db_session
    app.dependency_overrides[get_session] = override
    try:
        yield app
    finally:
        app.dependency_overrides.pop(get_session, None)


@pytest_asyncio.fixture
async def client(app_override):
    async with AsyncClient(
        transport=ASGITransport(app=app_override),
        base_url="http://test",
    ) as test_client:
        yield test_client


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepare_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield
    finally:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(
    scope="session",
    autouse=True
)
async def dispose_test_engine(prepare_database):
    yield
    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session(prepare_database):
    connection = await test_engine.connect()
    transaction = await connection.begin()
    session = TestSession(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()




@pytest.fixture
def api_path(app):
    def _path(
            route_name:str,
            **params
    ):
        return app.url_path_for(route_name, **params)
    return _path




""" Create user and GET token """
@pytest.fixture
def user_credentials():
    return {
        "email": f"test-{uuid4().hex[:8]}@example.ru",
        "password": "!TestPassword123",
    }


@pytest.fixture
def admin_credentials():
    return {
        "email": f"test-admin-{uuid4().hex[:8]}@example.ru",
        "password": "!AdminPassword123",
    }


@pytest_asyncio.fixture
async def user(
        db_session: AsyncSession,
        user_credentials: dict[str, str],
):
    user = UserModel(
        email=user_credentials["email"],
        password_hash=hash_password(user_credentials["password"]),
        role=UserRole.USER
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def admin(
        db_session: AsyncSession,
        admin_credentials: dict[str, str]
):
    admin = UserModel(
        email=admin_credentials["email"],
        password_hash=hash_password(admin_credentials["password"]),
        role=UserRole.ADMIN
    )
    db_session.add(admin)
    await db_session.commit()
    return admin


""" Create user and GET token """
@pytest_asyncio.fixture
async def auth_client(
        app_override,
        user: UserModel, # noqa: ARG001
        user_credentials: dict[str, str],
        api_path
):
    async with AsyncClient(
            transport=ASGITransport(app=app_override),
            base_url="http://test",
    ) as client:
        response = await client.post(
            url=api_path("login"),
            data={
                "username": user_credentials["email"],
                "password": user_credentials["password"],
            }
        )
        assert response.status_code == 200, response.text

        auth_token = response.json()["access_token"]
        client.headers["Authorization"] = f"Bearer {auth_token}"

        yield client


""" Create admin and GET token """
@pytest_asyncio.fixture()
async def admin_client(
        app_override,
        admin: BaseModel,
        admin_credentials: dict[str, str],
        api_path,
):
    async with AsyncClient(
            transport=ASGITransport(app=app_override),
            base_url="http://test",
    ) as client:
        response = await client.post(
            url=api_path("login"),
            data={
                "username": admin_credentials["email"],
                "password": admin_credentials["password"],
            }
        )
        assert response.status_code == 200, response.text

        auth_token = response.json()["access_token"]
        client.headers["Authorization"] = f"Bearer {auth_token}"

        yield client



@pytest_asyncio.fixture()
async def category(db_session: AsyncSession):
    return await create_category(db_session)


@pytest_asyncio.fixture()
async def list_categories(db_session: AsyncSession):
    return await create_list_categories(db_session)


@pytest_asyncio.fixture()
async def product(
        db_session,
        category
):
    return await create_product(
        db_session,
        category=category
    )


@pytest_asyncio.fixture()
async def products(
        db_session: AsyncSession,
        list_categories: list[CategoryModel],
):
    return await create_products(
        db_session=db_session,
        categories=list_categories,
    )


""" Payloads fixture """
@pytest.fixture
def post_category_payload():
    return make_category_payload()


@pytest.fixture
def update_category_payload():
    return make_update_category_payload()


@pytest.fixture
def update_product_payload(category: CategoryModel):
    return make_update_product_payload(
        category_id=category.id
    )


@pytest.fixture
def post_product_payload(category: CategoryModel):
    return make_product_payload(
        category_id=category.id
    )


@pytest.fixture
def post_cart_payload(product: ProductModel):
    return make_cart_payload(
        product_id=product.id
    )


@pytest.fixture
def update_cart_payload(product: ProductModel):
    return make_update_cart_item_payload()


""" Create Cart """
@pytest_asyncio.fixture()
async def cart_with_one_product(
        auth_client: AsyncClient,
        product: ProductModel,
        db_session: AsyncSession,
        post_cart_payload: dict[str, str],
        user_credentials: dict[str, str],
):
    user = (
        await db_session.execute(
            select(UserModel)
            .where(UserModel.email == user_credentials["email"])
        )
    ).scalar_one_or_none()
    assert user is not None, "User not found"
    new_cart = CartModel(
        user_id=user.id,
        product_id=product.id,
        quantity=post_cart_payload["quantity"],
    )
    db_session.add(new_cart)
    await db_session.flush()
    return new_cart


@pytest_asyncio.fixture()
async def cart_with_many_products(
        auth_client: AsyncClient,
        products: list[ProductModel],
        post_cart_payload: dict[str, str],
        db_session: AsyncSession,
        user_credentials: dict[str, str],
):
    user = (
        await db_session.execute(
            select(UserModel)
            .where(UserModel.email == user_credentials["email"])
        )
    ).scalar_one_or_none()
    assert user is not None, "User not found"
    cart = [
        CartModel(
            user_id=user.id,
            product_id=product.id,
            quantity=post_cart_payload["quantity"],
        ) for product in products
    ]
    db_session.add_all(cart)
    await db_session.flush()
    return cart