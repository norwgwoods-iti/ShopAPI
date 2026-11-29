from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr, BeforeValidator, \
    AfterValidator, Field
from pydantic_core import PydanticCustomError


SPECIAL_CHARS = frozenset("!@#$%^&*()_+={[]};:<>|./?,-")

def check_not_empty_password(value: Any) -> Any:
    raw = value.get_secret_value() if isinstance(value, SecretStr) else value
    if isinstance(raw, str) and not raw.strip():
        raise PydanticCustomError(
            "password_empty",
            "Password cannot be empty",
        )
    return value


def check_complexity_password(value: SecretStr) -> SecretStr:
    raw = value.get_secret_value()

    if raw != raw.strip():
        raise PydanticCustomError(
            "password_whitespace",
            "Password must not start or end with whitespace",
        )
    if not any(ch.isupper() for ch in raw):
        raise PydanticCustomError(
            "password_not_upper",
            "Password must contain at least one uppercase letter"
        )
    if not any(ch.isdigit() for ch in raw):
        raise PydanticCustomError(
            "password_not_digit",
            "Password must contain at least one digit"
        )
    if not any(ch in SPECIAL_CHARS for ch in raw):
        raise PydanticCustomError(
            "password_not_special_char",
            "Password must contain at least one special character"
        )
    return value


Password = Annotated[
    SecretStr,
    BeforeValidator(check_not_empty_password),
    Field(
        min_length=8,
        max_length=128,
    ),
    AfterValidator(check_complexity_password),
]

class AuthRequestSchema(BaseModel):
    email: EmailStr
    password: Password

class AuthResponseSchema(BaseModel):
    id: int
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)

class TokenRequestSchema(BaseModel):
    email: EmailStr
    password: str

    model_config = ConfigDict(from_attributes=True)

class TokenResponseSchema(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = ConfigDict(from_attributes=True)
