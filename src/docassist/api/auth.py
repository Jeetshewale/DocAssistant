from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from docassist.auth.tokens import TokenError, create_access_token, decode_access_token
from docassist.auth.users import (
    MIN_PASSWORD_LENGTH,
    User,
    UserExistsError,
    UserRepository,
    build_user_repository,
)
from docassist.config import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


@dataclass(frozen=True)
class AuthConfig:
    secret: str
    expire_minutes: int


def get_auth_config() -> AuthConfig:
    settings = get_settings()
    return AuthConfig(
        settings.jwt_secret.get_secret_value(), settings.jwt_expire_minutes
    )


@lru_cache
def get_users() -> UserRepository:
    return build_user_repository(get_settings())


UsersDep = Annotated[UserRepository, Depends(get_users)]
AuthDep = Annotated[AuthConfig, Depends(get_auth_config)]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], users: UsersDep, auth: AuthDep
) -> User:
    try:
        user_id = decode_access_token(token, auth.secret)
    except TokenError:
        raise _unauthorized("invalid or expired token") from None
    user = users.get(user_id)  # always re-read: a role change takes effect at once
    if user is None or not user.is_active:
        raise _unauthorized("invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: str):
    def check(user: CurrentUser) -> User:
        if user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "your role is not allowed to do this"
            )
        return user

    return check


@router.post("/login")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    users: UsersDep,
    auth: AuthDep,
):
    user = users.authenticate(form.username, form.password)
    if user is None:
        raise _unauthorized("wrong username or password")
    token = create_access_token(user.id, auth.secret, auth.expire_minutes)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def me(user: CurrentUser):
    return {"id": user.id, "username": user.username, "role": user.role}


def get_registration_open() -> bool:
    return get_settings().allow_registration


class RegisterRequest(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,30}$")
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    users: UsersDep,
    is_open: Annotated[bool, Depends(get_registration_open)],
):
    if not is_open:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "sign-ups are closed right now")
    try:
        # The role is fixed here: nobody can choose their own role.
        user = users.create(body.username, body.password, role="editor")
    except UserExistsError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "that username is taken"
        ) from None
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from None
    return {"id": user.id, "username": user.username, "role": user.role}
