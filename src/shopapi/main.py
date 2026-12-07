import contextlib
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


from shopapi.api.v1.router import main_router
from shopapi.db.base import Base
from shopapi.db.session import engine


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    print("TABLES:", list(Base.metadata.tables.keys()))  # ← временно
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


app = FastAPI(
    title="Shop API",
    lifespan=lifespan
)


BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(
    directory=BASE_DIR / "static"),
    name="static"
)
templates = Jinja2Templates(directory=BASE_DIR / "templates")


app.include_router(
    main_router,
    prefix="/api/v1"
)

@app.get("/health")
async def health_check():
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code = 503,
            detail="Database connection failed.",
        ) from exc
    return {"status": "ok"}


@app.exception_handler(HTTPException)
async def http_exception_handler(
        request: Request,
        exc: HTTPException
):
    return JSONResponse(
        status_code = exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "detail": exc.detail
        },
    )


SENSITIVE_FIELDS = {"password", "old_password", "new_password", "password_confirm"}
# Перехват input поля для password
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
):
    errors = []
    for err in exc.errors():
        clean_err = err.copy()
        if any(str(part) in SENSITIVE_FIELDS for part in clean_err.get("loc", ())):
            clean_err["input"] = "*********"
        clean_err.pop("url", None)
        errors.append(clean_err)

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": True,
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "detail": jsonable_encoder(errors),
        },
    )


# @app.post("/create_table")
# async def create_table():
#     try:
#         async with engine.begin() as conn:
#             await conn.run_sync(Base.metadata.create_all)
#     except SQLAlchemyError as exc:
#         raise HTTPException(
#             status_code = 500,
#             detail="Create table failed.",
#         )
#     return {"status": "ok"}